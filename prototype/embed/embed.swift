// Embeddings from the models that are part of macOS. They run on this machine and send nothing over the network.
// ./embed sentence|contextual < texts.jsonl > vectors.f32     Each input line is one JSON string.
import Foundation
import NaturalLanguage

let mode = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "contextual"
var texts: [String] = []
while let line = readLine() { texts.append(try! JSONDecoder().decode([String].self, from: Data(line.utf8))[0]) }

let workers = 6
let size = mode == "sentence" ? 640 : 512
var out = [Float](repeating: 0, count: texts.count * size)
let lock = NSLock()
DispatchQueue.concurrentPerform(iterations: workers) { w in
  let sentence = mode == "sentence" ? NLEmbedding.sentenceEmbedding(for: .german) : nil
  let context = mode == "sentence" ? nil : NLContextualEmbedding(language: .german)
  try? context?.load()
  for i in stride(from: w, to: texts.count, by: workers) {
    autoreleasepool {
      var v = [Double](repeating: 0, count: size)
      if let s = sentence, let r = s.vector(for: texts[i]) { v = r }
      if let c = context, let r = try? c.embeddingResult(for: texts[i], language: .german) {
        var n = 0.0
        r.enumerateTokenVectors(in: texts[i].startIndex..<texts[i].endIndex) { t, _ in
          for k in 0..<size { v[k] += t[k] }
          n += 1
          return true
        }
        if n > 0 { for k in 0..<size { v[k] /= n } }
      }
      lock.lock()
      for k in 0..<size { out[i * size + k] = Float(v[k]) }
      lock.unlock()
    }
  }
}
out.withUnsafeBytes { FileHandle.standardOutput.write(Data($0)) }
