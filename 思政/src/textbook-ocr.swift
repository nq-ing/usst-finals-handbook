import Foundation
import Vision

struct Line: Encodable {
    let text: String
    let confidence: Float
    let corners: [[Double]]
}

let request = VNRecognizeTextRequest()
request.revision = VNRecognizeTextRequestRevision3
request.recognitionLevel = .accurate
request.recognitionLanguages = ["zh-Hans", "en-US"]
request.usesLanguageCorrection = false

func point(_ point: CGPoint) -> [Double] {
    [point.x, 1 - point.y]
}

let encoder = JSONEncoder()
while let path = readLine() {
    do {
        let output = try autoreleasepool {
            let image = VNImageRequestHandler(url: URL(fileURLWithPath: path))
            try image.perform([request])
            let lines = (request.results ?? []).compactMap { observation -> Line? in
                guard let candidate = observation.topCandidates(1).first else { return nil }
                let corners = [observation.topLeft, observation.topRight,
                               observation.bottomRight, observation.bottomLeft].map(point)
                return Line(text: candidate.string, confidence: candidate.confidence, corners: corners)
            }
            return try encoder.encode(lines)
        }
        print(String(decoding: output, as: UTF8.self))
        fflush(stdout)
    } catch {
        FileHandle.standardError.write(Data("\(path): \(error)\n".utf8))
        exit(1)
    }
}
