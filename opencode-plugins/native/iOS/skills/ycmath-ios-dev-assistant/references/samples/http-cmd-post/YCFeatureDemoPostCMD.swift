//
//  YCFeatureDemoPostCMD.swift
//  YCMath-iOS — 样板间骨架（非工程编译目标）
//
//  Copyright © 光合. All rights reserved.
//
//  用法：复制到 HttpCommands/ 或 VC/<模块>/CMD/，改类名、路径与参数字段。
//

import UIKit
import YCPlatformNetwork

/// 带参 POST 示例；路径不含 Host
@objc public class YCFeatureDemoPostCMD: YCMathRequest {

    // TODO: 换成真实入参字段
    private var userId: String?
    private var type: Int?

    @objc public init(userId: String?, type: Int?) {
        self.userId = userId
        self.type = type
        super.init()
    }

    @objc public override init() {
        super.init()
    }

    @objc public override func requestUrl() -> String {
        // TODO: 真实路径
        return "example/path/submit"
    }

    public override func requestMethod() -> YTKRequestMethod {
        .POST
    }

    public override func requestArgument() -> Any? {
        var params: [String: Any] = [:]
        if let userId = userId {
            params["userId"] = userId
        }
        if let type = type {
            params["type"] = type
        }
        return params
    }
}
