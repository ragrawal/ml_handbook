// Prints the words in an audio file with their times: "start<TAB>end<TAB>word", one per line.
// Runs only on this Mac (on-device recognition). If the Mac cannot do that, it stops. It never uploads audio.
import Foundation
import Speech

var words: [Double: (end: Double, text: String)] = [:]
var finished = false
var failure: String?
let url = URL(fileURLWithPath: CommandLine.arguments[1])

SFSpeechRecognizer.requestAuthorization { status in
    guard status == .authorized else { failure = "speech recognition not allowed (status \(status.rawValue)); allow it for your terminal in System Settings"; finished = true; return }
    guard let rec = SFSpeechRecognizer(locale: Locale(identifier: "en-US")), rec.isAvailable else { failure = "recognizer unavailable"; finished = true; return }
    guard rec.supportsOnDeviceRecognition else { failure = "this Mac cannot recognise speech on the device; not sending audio anywhere"; finished = true; return }
    let req = SFSpeechURLRecognitionRequest(url: url)
    req.requiresOnDeviceRecognition = true
    req.shouldReportPartialResults = true
    rec.recognitionTask(with: req) { result, error in
        if let r = result {
            // Partial results restart after a long pause, so keep every word by its start time.
            for s in r.bestTranscription.segments { words[s.timestamp] = (s.timestamp + s.duration, s.substring) }
            if r.isFinal { finished = true }
        } else if let e = error { failure = "\(e)"; finished = true }
    }
}
let t0 = Date()
while !finished && Date().timeIntervalSince(t0) < 120 { RunLoop.main.run(until: Date().addingTimeInterval(0.1)) }
if let f = failure, words.isEmpty { FileHandle.standardError.write(Data("ERROR: \(f)\n".utf8)); exit(1) }
for k in words.keys.sorted() { print(String(format: "%.2f\t%.2f\t%@", k, words[k]!.end, words[k]!.text)) }
