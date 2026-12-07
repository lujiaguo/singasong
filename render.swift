// 用法：render events.csv out.wav
// events.csv 每行：开始秒,结束秒,MIDI音高,力度
// 使用 macOS 自带 GM 音色库中的原声大钢琴，离线渲染为 WAV。
import AVFoundation

let args = CommandLine.arguments
guard args.count == 3 else { print("usage: render events.csv out.wav"); exit(1) }

struct Ev { let time: Double; let on: Bool; let note: UInt8; let vel: UInt8 }
var events: [Ev] = []
for line in try! String(contentsOfFile: args[1], encoding: .utf8).split(separator: "\n") {
    let f = line.split(separator: ",")
    let s = Double(f[0])!, e = Double(f[1])!, n = UInt8(f[2])!, v = UInt8(f[3])!
    events.append(Ev(time: s, on: true, note: n, vel: v))
    events.append(Ev(time: e, on: false, note: n, vel: 0))
}
events.sort { $0.time != $1.time ? $0.time < $1.time : (!$0.on && $1.on) }

let sampleRate = 44100.0
let format = AVAudioFormat(standardFormatWithSampleRate: sampleRate, channels: 2)!
let engine = AVAudioEngine()
let sampler = AVAudioUnitSampler()
engine.attach(sampler)
engine.connect(sampler, to: engine.mainMixerNode, format: format)

let block: AVAudioFrameCount = 256
try! engine.enableManualRenderingMode(.offline, format: format, maximumFrameCount: block)
let dls = URL(fileURLWithPath: "/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls")
try! sampler.loadSoundBankInstrument(at: dls, program: 0,
                                     bankMSB: UInt8(kAUSampler_DefaultMelodicBankMSB),
                                     bankLSB: UInt8(kAUSampler_DefaultBankLSB))
try! engine.start()

let tail = 2.5
let totalFrames = AVAudioFramePosition(((events.last?.time ?? 0) + tail) * sampleRate)
let out = try! AVAudioFile(forWriting: URL(fileURLWithPath: args[2]), settings: format.settings,
                           commonFormat: .pcmFormatFloat32, interleaved: false)
let buffer = AVAudioPCMBuffer(pcmFormat: engine.manualRenderingFormat, frameCapacity: block)!

var idx = 0
var pos: AVAudioFramePosition = 0
while pos < totalFrames {
    let now = Double(pos) / sampleRate
    while idx < events.count && events[idx].time <= now {
        let e = events[idx]
        if e.on { sampler.startNote(e.note, withVelocity: e.vel, onChannel: 0) }
        else { sampler.stopNote(e.note, onChannel: 0) }
        idx += 1
    }
    let n = AVAudioFrameCount(min(Int64(block), totalFrames - pos))
    let status = try! engine.renderOffline(n, to: buffer)
    guard status == .success else { print("render error \(status)"); exit(2) }
    let gain: Float = 3.2  // DLS 钢琴输出偏小，统一放大（合奏峰值约 0.8，不削波）
    for ch in 0..<Int(buffer.format.channelCount) {
        let p = buffer.floatChannelData![ch]
        for i in 0..<Int(buffer.frameLength) { p[i] *= gain }
    }
    try! out.write(from: buffer)
    pos += AVAudioFramePosition(n)
}
engine.stop()
out.close()  // 写回 WAV 头（脚本顶层的全局变量不会被释放，必须显式关闭）
