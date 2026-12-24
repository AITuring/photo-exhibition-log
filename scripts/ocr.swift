import Foundation
import Vision
import ImageIO
while let line=readLine() {
    autoreleasepool {
        guard let pair=try? JSONDecoder().decode([String].self, from:Data(line.utf8)),pair.count==2 else {
            print("[]");return
        }
        var out=[pair[0]]
        defer {print(String(data:try! JSONEncoder().encode(out),encoding:.utf8)!)}
        let options=[kCGImageSourceCreateThumbnailFromImageIfAbsent:true,kCGImageSourceThumbnailMaxPixelSize:2200,kCGImageSourceCreateThumbnailWithTransform:true] as CFDictionary
        guard let source=CGImageSourceCreateWithURL(URL(fileURLWithPath:pair[1]) as CFURL,nil),
              let image=CGImageSourceCreateThumbnailAtIndex(source,0,options) else {out.append("无法解码");return}
        let request=VNRecognizeTextRequest()
        request.recognitionLanguages=["zh-Hans","zh-Hant","en-US"]
        request.minimumTextHeight=0.007
        do {
            try VNImageRequestHandler(cgImage:image,options:[:]).perform([request])
            for r in request.results ?? [] {
                if let text=r.topCandidates(1).first {out.append(text.string)}
            }
        } catch {out.append("OCR 失败")}
    }
}
