# 灵听 - 智能音频转文字工具 设计文档

## 1. 系统架构

### 1.1 整体架构

本系统采用桌面应用架构，基于 Electron 框架实现跨平台支持。系统分为以下主要层次：

```
┌─────────────────────────────────────────┐
│         用户界面层 (UI Layer)            │
│    React + TypeScript + Tailwind CSS    │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│       业务逻辑层 (Business Layer)        │
│  - 文件管理  - 转换控制  - 编辑器       │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│       服务层 (Service Layer)             │
│  - 音频处理  - 语音识别  - 文件输出     │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│       基础设施层 (Infrastructure)        │
│  - Electron IPC  - FFmpeg  - Vosk       │
└─────────────────────────────────────────┘
```

### 1.2 技术栈选择

**前端框架**:
- Electron 28+ (跨平台桌面应用框架)
- React 18+ (UI 组件库)
- TypeScript 5+ (类型安全)
- Tailwind CSS (样式框架)
- Zustand (状态管理)

**音频处理**:
- FFmpeg (音频格式转换和处理)
- WaveSurfer.js (波形图显示)

**语音识别**:
- Vosk (离线语音识别引擎)
- 模型路径: E:\mybooks\speech-text\model\

**构建工具**:
- Vite (快速构建)
- Electron Builder (打包)

## 2. 核心模块设计

### 2.1 文件管理模块 (FileManager)

**职责**: 处理音频文件的导入、验证和队列管理

**接口设计**:
```typescript
interface AudioFile {
  id: string;
  name: string;
  path: string;
  format: AudioFormat;
  size: number;
  duration: number;
  status: FileStatus;
  progress: number;
  error?: string;
}

type AudioFormat = 'mp3' | 'wav' | 'aac' | 'flac' | 'm4a' | 'ogg';
type FileStatus = 'pending' | 'processing' | 'completed' | 'failed';

class FileManager {
  addFiles(files: File[]): Promise<AudioFile[]>;
  removeFile(id: string): void;
  validateFormat(file: File): boolean;
  getFileInfo(path: string): Promise<AudioFile>;
  clearCompleted(): void;
}
```

**验证规则**:
- 检查文件扩展名是否在支持列表中
- 使用 FFmpeg 验证文件是否为有效音频
- 获取音频时长和采样率信息


### 2.2 音频处理模块 (AudioProcessor)

**职责**: 音频格式转换、预处理和分析

**接口设计**:
```typescript
interface AudioProcessOptions {
  denoise?: boolean;
  normalize?: boolean;
  targetFormat?: 'wav'; // Vosk 需要 WAV 格式
  sampleRate?: number; // 默认 16000 Hz
}

class AudioProcessor {
  convertToWav(inputPath: string, outputPath: string): Promise<string>;
  extractAudioInfo(path: string): Promise<AudioInfo>;
  preprocess(path: string, options: AudioProcessOptions): Promise<string>;
  generateWaveform(path: string): Promise<WaveformData>;
}

interface AudioInfo {
  duration: number;
  sampleRate: number;
  channels: number;
  bitrate: number;
}
```

**实现细节**:
- 使用 FFmpeg 进行格式转换
- 转换参数: `-ar 16000 -ac 1 -f wav` (16kHz, 单声道)
- 预处理使用 FFmpeg 滤镜: `afftdn` (降噪), `loudnorm` (音量标准化)

### 2.3 语音识别模块 (SpeechRecognizer)

**职责**: 调用 Vosk 引擎进行语音识别

**接口设计**:
```typescript
interface RecognitionOptions {
  language: Language;
  modelPath: string;
  enableTimestamps: boolean;
}

type Language = 'zh-CN' | 'en-US' | 'zh-en';

interface RecognitionResult {
  text: string;
  segments: TranscriptSegment[];
  confidence: number;
}

interface TranscriptSegment {
  text: string;
  start: number; // 秒
  end: number;   // 秒
  confidence: number;
}

class SpeechRecognizer {
  initialize(modelPath: string): Promise<void>;
  recognize(audioPath: string, options: RecognitionOptions): Promise<RecognitionResult>;
  recognizeStream(audioStream: ReadableStream, callback: (segment: TranscriptSegment) => void): void;
  cancel(): void;
}
```

**实现细节**:
- 使用 Vosk Node.js 绑定
- 模型加载路径: E:\mybooks\speech-text\model\
- 支持流式识别，实时返回结果
- 每个音频块大小: 4096 字节


### 2.4 转换控制模块 (TranscriptionController)

**职责**: 协调整个转换流程，管理任务队列

**接口设计**:
```typescript
interface TranscriptionTask {
  fileId: string;
  status: TaskStatus;
  progress: number;
  result?: RecognitionResult;
  error?: Error;
}

type TaskStatus = 'queued' | 'preprocessing' | 'recognizing' | 'completed' | 'failed' | 'cancelled';

class TranscriptionController {
  startQueue(): void;
  pauseQueue(): void;
  cancelTask(fileId: string): void;
  getTaskStatus(fileId: string): TranscriptionTask;
  onProgress(callback: (task: TranscriptionTask) => void): void;
}
```

**处理流程**:
1. 从队列获取待处理文件
2. 调用 AudioProcessor 转换为 WAV 格式
3. 调用 SpeechRecognizer 进行识别
4. 更新进度和状态
5. 识别完成后调用 FileExporter 导出结果
6. 处理下一个文件

### 2.5 文件导出模块 (FileExporter)

**职责**: 将识别结果导出为 TXT 和 SRT 格式

**接口设计**:
```typescript
interface ExportOptions {
  outputDir: string;
  formats: ExportFormat[];
  textOptions?: TextExportOptions;
  srtOptions?: SrtExportOptions;
}

type ExportFormat = 'txt' | 'srt';

interface TextExportOptions {
  includeTimestamps: boolean;
  segmentBy: 'time' | 'sentence';
  timeInterval?: number; // 秒，当 segmentBy='time' 时使用
}

interface SrtExportOptions {
  maxCharsPerLine: number; // 默认 42
  maxLinesPerSubtitle: number; // 默认 2
}

class FileExporter {
  exportTxt(result: RecognitionResult, options: TextExportOptions): Promise<string>;
  exportSrt(result: RecognitionResult, options: SrtExportOptions): Promise<string>;
  saveToFile(content: string, path: string): Promise<void>;
}
```

**TXT 格式示例**:
```
[00:00:00] 欢迎使用灵听音频转文字工具。
[00:00:05] 这是一款高准确率的语音识别软件。
```

**SRT 格式示例**:
```
1
00:00:00,000 --> 00:00:05,000
欢迎使用灵听音频转文字工具。

2
00:00:05,000 --> 00:00:10,000
这是一款高准确率的语音识别软件。
```


### 2.6 编辑器模块 (TranscriptEditor)

**职责**: 提供文本编辑和音频同步功能

**接口设计**:
```typescript
interface EditorState {
  segments: EditableSegment[];
  currentSegmentIndex: number;
  isPlaying: boolean;
  currentTime: number;
}

interface EditableSegment {
  id: string;
  text: string;
  start: number;
  end: number;
  isHighlighted: boolean;
}

class TranscriptEditor {
  loadTranscript(result: RecognitionResult): void;
  updateSegmentText(id: string, text: string): void;
  updateSegmentTime(id: string, start: number, end: number): void;
  findAndReplace(find: string, replace: string): number;
  syncWithAudio(currentTime: number): void;
  exportEdited(): RecognitionResult;
}
```

**同步机制**:
- 音频播放时，每 100ms 更新一次当前时间
- 根据时间查找对应的文本段落并高亮
- 点击文本段落时，通知音频播放器跳转

### 2.7 设置管理模块 (SettingsManager)

**职责**: 管理应用配置和用户偏好

**接口设计**:
```typescript
interface AppSettings {
  engine: EngineType;
  language: Language;
  outputDir: string;
  textFormat: TextExportOptions;
  srtFormat: SrtExportOptions;
  audioPreprocess: AudioProcessOptions;
}

type EngineType = 'offline' | 'cloud';

class SettingsManager {
  loadSettings(): AppSettings;
  saveSettings(settings: Partial<AppSettings>): void;
  resetToDefaults(): void;
  validateSettings(settings: AppSettings): boolean;
}
```

**默认配置**:
```typescript
const DEFAULT_SETTINGS: AppSettings = {
  engine: 'offline',
  language: 'zh-CN',
  outputDir: '~/Documents/灵听输出',
  textFormat: {
    includeTimestamps: true,
    segmentBy: 'sentence'
  },
  srtFormat: {
    maxCharsPerLine: 42,
    maxLinesPerSubtitle: 2
  },
  audioPreprocess: {
    denoise: false,
    normalize: false
  }
};
```

## 3. 用户界面设计

### 3.1 主窗口布局

```
┌────────────────────────────────────────────────────┐
│  灵听                                    [_][□][×] │
├────────────────────────────────────────────────────┤
│  [文件] [编辑] [设置] [帮助]                       │
├────────────────────────────────────────────────────┤
│                                                    │
│  ┌──────────────────────────────────────────────┐ │
│  │     拖拽音频文件到此处或点击选择文件          │ │
│  │              [选择文件] [选择文件夹]          │ │
│  └──────────────────────────────────────────────┘ │
│                                                    │
│  文件列表:                                         │
│  ┌──────────────────────────────────────────────┐ │
│  │ ☑ audio1.mp3    [████████░░] 80%  处理中     │ │
│  │ ☐ audio2.wav    [          ]  0%   待处理    │ │
│  │ ☑ audio3.flac   [██████████] 100% 已完成     │ │
│  └──────────────────────────────────────────────┘ │
│                                                    │
│  [开始转换] [暂停] [清除已完成]                    │
│                                                    │
└────────────────────────────────────────────────────┘
```


### 3.2 编辑器窗口布局

```
┌────────────────────────────────────────────────────┐
│  编辑: audio1.mp3                        [_][□][×] │
├────────────────────────────────────────────────────┤
│  [保存] [导出TXT] [导出SRT] [查找替换]             │
├──────────────────────┬─────────────────────────────┤
│                      │                             │
│  ┌────────────────┐  │  [00:00:00] 欢迎使用灵听   │
│  │   波形图       │  │  音频转文字工具。           │
│  │   ▁▂▃▅▇▅▃▂▁   │  │                             │
│  └────────────────┘  │  [00:00:05] 这是一款高准   │
│                      │  确率的语音识别软件。       │
│  [▶] ━━●━━━━━━━━   │                             │
│  00:00:12 / 01:23:45 │  [00:00:10] 支持多种音频   │
│                      │  格式和批量处理。           │
│  音量: [━━━━━●━━━]  │                             │
│  速度: [1.0x ▼]      │                             │
│                      │                             │
└──────────────────────┴─────────────────────────────┘
```

### 3.3 设置面板

```
┌────────────────────────────────────────┐
│  设置                          [×]     │
├────────────────────────────────────────┤
│                                        │
│  识别引擎:                             │
│  ○ 离线引擎 (标准)                     │
│  ○ 云端引擎 (高精度) [需配置API]       │
│                                        │
│  语言选择:                             │
│  [中文普通话 ▼]                        │
│                                        │
│  输出设置:                             │
│  输出文件夹: [C:\Users\...\灵听输出]   │
│              [浏览...]                 │
│                                        │
│  文本格式:                             │
│  ☑ 包含时间戳                          │
│  分段方式: [按句子 ▼]                  │
│                                        │
│  字幕格式:                             │
│  每行最大字符数: [42]                  │
│  每条字幕最大行数: [2]                 │
│                                        │
│  音频预处理:                           │
│  ☐ 启用降噪                            │
│  ☐ 音量标准化                          │
│                                        │
│         [恢复默认] [取消] [保存]       │
│                                        │
└────────────────────────────────────────┘
```

## 4. 数据流设计

### 4.1 文件添加流程

```
用户拖拽文件
    ↓
FileManager.addFiles()
    ↓
验证文件格式
    ↓
FFmpeg 获取音频信息
    ↓
创建 AudioFile 对象
    ↓
添加到文件列表
    ↓
更新 UI 显示
```

### 4.2 转换处理流程

```
用户点击"开始转换"
    ↓
TranscriptionController.startQueue()
    ↓
从队列获取第一个待处理文件
    ↓
AudioProcessor.convertToWav()
    ├─ 更新状态: preprocessing
    └─ 更新进度: 0-20%
    ↓
SpeechRecognizer.recognize()
    ├─ 更新状态: recognizing
    ├─ 流式返回识别结果
    └─ 更新进度: 20-90%
    ↓
FileExporter.exportTxt/Srt()
    ├─ 生成输出文件
    └─ 更新进度: 90-100%
    ↓
更新状态: completed
    ↓
处理下一个文件
```


### 4.3 编辑同步流程

```
音频播放器更新时间 (每100ms)
    ↓
TranscriptEditor.syncWithAudio(currentTime)
    ↓
查找当前时间对应的段落
    ↓
高亮显示该段落
    ↓
自动滚动到可见区域

用户点击文本段落
    ↓
获取段落的开始时间
    ↓
通知音频播放器跳转
    ↓
播放器更新播放位置
```

## 5. 错误处理设计

### 5.1 错误类型定义

```typescript
enum ErrorCode {
  UNSUPPORTED_FORMAT = 'UNSUPPORTED_FORMAT',
  FILE_NOT_FOUND = 'FILE_NOT_FOUND',
  INVALID_AUDIO = 'INVALID_AUDIO',
  MODEL_NOT_FOUND = 'MODEL_NOT_FOUND',
  RECOGNITION_FAILED = 'RECOGNITION_FAILED',
  EXPORT_FAILED = 'EXPORT_FAILED',
  INSUFFICIENT_MEMORY = 'INSUFFICIENT_MEMORY',
  DISK_FULL = 'DISK_FULL'
}

interface AppError {
  code: ErrorCode;
  message: string;
  details?: string;
  suggestion?: string;
}
```

### 5.2 错误处理策略

| 错误类型 | 处理方式 | 用户提示 |
|---------|---------|---------|
| 不支持的格式 | 跳过该文件 | "文件格式不支持，请使用 MP3/WAV/AAC/FLAC/M4A/OGG" |
| 文件损坏 | 跳过该文件 | "音频文件损坏或无法读取" |
| 模型未找到 | 停止处理 | "识别模型未找到，请检查模型路径配置" |
| 识别失败 | 重试3次 | "识别失败，正在重试..." |
| 内存不足 | 暂停队列 | "内存不足，请关闭其他程序后继续" |
| 磁盘空间不足 | 停止处理 | "磁盘空间不足，请清理空间后重试" |

### 5.3 日志记录

```typescript
interface LogEntry {
  timestamp: Date;
  level: 'info' | 'warn' | 'error';
  module: string;
  message: string;
  details?: any;
}

class Logger {
  info(module: string, message: string, details?: any): void;
  warn(module: string, message: string, details?: any): void;
  error(module: string, message: string, details?: any): void;
  exportLogs(): string;
}
```

日志文件位置: `~/AppData/Local/灵听/logs/app.log`

## 6. 性能优化设计

### 6.1 音频处理优化

- **分块处理**: 大文件分块读取，避免一次性加载到内存
- **并行处理**: 音频转换和识别可以流水线并行
- **缓存机制**: 已转换的 WAV 文件缓存，避免重复转换

### 6.2 UI 响应优化

- **虚拟滚动**: 文件列表使用虚拟滚动，支持大量文件
- **防抖处理**: 编辑器输入使用防抖，减少不必要的更新
- **Web Worker**: 波形图生成在 Worker 中进行，不阻塞主线程

### 6.3 内存管理

```typescript
class MemoryManager {
  private maxMemoryUsage = 2 * 1024 * 1024 * 1024; // 2GB
  
  checkMemory(): boolean {
    const usage = process.memoryUsage();
    return usage.heapUsed < this.maxMemoryUsage;
  }
  
  clearCache(): void {
    // 清理临时文件和缓存
  }
}
```

## 7. 安全性设计

### 7.1 文件路径验证

```typescript
class PathValidator {
  isValidPath(path: string): boolean {
    // 防止路径遍历攻击
    const normalized = path.normalize(path);
    return !normalized.includes('..');
  }
  
  sanitizeFilename(filename: string): string {
    // 移除特殊字符
    return filename.replace(/[<>:"/\\|?*]/g, '_');
  }
}
```

### 7.2 数据隐私

- 离线模式下，所有数据处理在本地完成
- 不收集用户音频内容或识别结果
- 临时文件在处理完成后自动删除
- 提供"清除所有数据"功能


## 8. 测试策略

### 8.1 单元测试

**测试框架**: Vitest

**测试覆盖**:
- FileManager: 文件验证、格式检查
- AudioProcessor: 格式转换、音频信息提取
- SpeechRecognizer: 模型加载、识别结果解析
- FileExporter: TXT/SRT 格式生成
- TranscriptEditor: 文本编辑、时间同步

### 8.2 集成测试

**测试场景**:
- 完整的转换流程（从文件添加到结果导出）
- 批量处理多个文件
- 编辑器与音频播放器同步
- 设置保存和加载

### 8.3 端到端测试

**测试工具**: Playwright

**测试用例**:
- 用户拖拽文件并开始转换
- 用户编辑转换结果并保存
- 用户修改设置并应用
- 错误场景处理（无效文件、模型缺失等）

### 8.4 性能测试

**测试指标**:
- 启动时间 < 3秒
- 1小时音频转换时间 < 2小时
- UI 响应时间 < 100ms
- 内存占用 < 2GB

## 9. 部署设计

### 9.1 打包配置

**Electron Builder 配置**:
```json
{
  "appId": "com.lingting.transcription",
  "productName": "灵听",
  "directories": {
    "output": "dist"
  },
  "files": [
    "dist-electron/**/*",
    "dist/**/*",
    "node_modules/**/*",
    "package.json"
  ],
  "win": {
    "target": ["nsis"],
    "icon": "icon.ico"
  },
  "mac": {
    "target": ["dmg"],
    "icon": "icon.icns",
    "category": "public.app-category.productivity"
  },
  "nsis": {
    "oneClick": false,
    "allowToChangeInstallationDirectory": true,
    "createDesktopShortcut": true,
    "createStartMenuShortcut": true
  }
}
```

### 9.2 依赖打包

**需要打包的二进制文件**:
- FFmpeg 可执行文件 (Windows: ffmpeg.exe, macOS: ffmpeg)
- Vosk 模型文件（可选，提供下载器）

**打包策略**:
- 基础安装包不包含模型文件（减小体积）
- 首次启动时检测模型，提供下载选项
- 或提供完整版安装包（包含模型）

### 9.3 自动更新

```typescript
interface UpdateInfo {
  version: string;
  releaseDate: string;
  releaseNotes: string;
  downloadUrl: string;
}

class AutoUpdater {
  checkForUpdates(): Promise<UpdateInfo | null>;
  downloadUpdate(info: UpdateInfo): Promise<void>;
  installUpdate(): void;
}
```

## 10. 正确性属性 (Correctness Properties)

### 10.1 文件处理属性

**属性 1.1**: 文件格式验证的完整性
- **描述**: 对于任何输入文件，系统必须正确识别其格式是否被支持
- **形式化**: `∀ file: isSupported(file) ⟺ file.extension ∈ SUPPORTED_FORMATS`
- **测试策略**: 使用属性测试生成各种文件扩展名，验证识别正确性

**属性 1.2**: 文件队列的顺序性
- **描述**: 文件按添加顺序处理，不会出现乱序
- **形式化**: `∀ i, j: addTime(file_i) < addTime(file_j) ⟹ processTime(file_i) ≤ processTime(file_j)`
- **测试策略**: 添加多个文件，验证处理顺序与添加顺序一致

### 10.2 音频转换属性

**属性 2.1**: 音频时长保持不变
- **描述**: 格式转换后，音频时长应保持不变（误差 < 0.1秒）
- **形式化**: `|duration(original) - duration(converted)| < 0.1`
- **测试策略**: 转换各种时长的音频，比较转换前后时长

**属性 2.2**: 采样率转换正确性
- **描述**: 转换为 16kHz 采样率后，音频信息应正确
- **形式化**: `sampleRate(convertToWav(audio)) = 16000`
- **测试策略**: 验证转换后的 WAV 文件采样率

### 10.3 识别结果属性

**属性 3.1**: 时间戳的单调性
- **描述**: 识别结果中的时间戳必须单调递增
- **形式化**: `∀ i: segments[i].end ≤ segments[i+1].start`
- **测试策略**: 检查所有识别结果的时间戳顺序

**属性 3.2**: 时间戳的有效性
- **描述**: 所有时间戳必须在音频时长范围内
- **形式化**: `∀ segment: 0 ≤ segment.start < segment.end ≤ audioDuration`
- **测试策略**: 验证所有段落的时间戳范围

### 10.4 文件导出属性

**属性 4.1**: SRT 格式的规范性
- **描述**: 导出的 SRT 文件必须符合标准格式
- **形式化**: 每个字幕块包含序号、时间轴、文本和空行
- **测试策略**: 解析导出的 SRT 文件，验证格式正确性

**属性 4.2**: 文本内容的一致性
- **描述**: TXT 和 SRT 导出的文本内容应一致（忽略格式）
- **形式化**: `extractText(txt) = extractText(srt)`
- **测试策略**: 比较两种格式的纯文本内容

### 10.5 编辑器属性

**属性 5.1**: 编辑操作的可逆性
- **描述**: 撤销操作应能恢复到编辑前的状态
- **形式化**: `undo(edit(state)) = state`
- **测试策略**: 执行编辑和撤销操作，验证状态恢复

**属性 5.2**: 时间同步的准确性
- **描述**: 高亮的文本段落应对应当前播放时间
- **形式化**: `highlighted.start ≤ currentTime < highlighted.end`
- **测试策略**: 在不同时间点验证高亮段落的正确性

## 11. 扩展性设计

### 11.1 插件架构（V2.0）

```typescript
interface TranscriptionPlugin {
  name: string;
  version: string;
  initialize(): Promise<void>;
  process(audio: AudioFile): Promise<RecognitionResult>;
}

class PluginManager {
  registerPlugin(plugin: TranscriptionPlugin): void;
  getAvailablePlugins(): TranscriptionPlugin[];
  enablePlugin(name: string): void;
  disablePlugin(name: string): void;
}
```

### 11.2 云端引擎集成（V2.0）

```typescript
interface CloudEngine {
  name: string;
  authenticate(apiKey: string): Promise<boolean>;
  transcribe(audioPath: string): Promise<RecognitionResult>;
  estimateCost(duration: number): number;
}

class OpenAIWhisperEngine implements CloudEngine {
  // 实现 OpenAI Whisper API 集成
}

class AzureSpeechEngine implements CloudEngine {
  // 实现 Azure Speech API 集成
}
```

### 11.3 说话人分离（V2.0）

```typescript
interface SpeakerDiarization {
  detectSpeakers(audio: AudioFile): Promise<Speaker[]>;
  assignSpeakers(segments: TranscriptSegment[], speakers: Speaker[]): TranscriptSegment[];
}

interface Speaker {
  id: string;
  label: string; // "发言人A", "发言人B"
  segments: TimeRange[];
}
```

## 12. 开发里程碑

### 阶段 1: 核心功能（4周）
- 文件管理和验证
- 音频格式转换
- Vosk 集成和基本识别
- TXT/SRT 导出

### 阶段 2: 用户界面（3周）
- 主窗口和文件列表
- 拖拽功能
- 进度显示
- 设置面板

### 阶段 3: 编辑器（3周）
- 音频播放器
- 波形图显示
- 文本编辑器
- 音频文本同步

### 阶段 4: 优化和测试（2周）
- 性能优化
- 错误处理
- 单元测试和集成测试
- 用户测试和反馈

### 阶段 5: 打包和发布（1周）
- Electron Builder 配置
- 安装包生成
- 用户手册编写
- 发布准备

**总计**: 13周（约3个月）
