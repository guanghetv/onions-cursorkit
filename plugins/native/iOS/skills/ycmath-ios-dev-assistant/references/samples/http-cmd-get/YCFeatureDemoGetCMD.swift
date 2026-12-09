//
//  YCFeatureDemoGetCMD.swift
//  YCMath-iOS — 样板间骨架（非工程编译目标）
//
//  Copyright © 光合. All rights reserved.
//
//  用法：复制到 HttpCommands/ 或 VC/<模块>/CMD/，改类名与 requestUrl。
//

import UIKit
import YCPlatformNetwork

/// 无参 GET 示例；路径不含 Host（Host 由 YCNetWorkURLUtil 管理）
@objc class YCFeatureDemoGetCMD: YCMathRequest {

    override func requestUrl() -> String {
        // TODO: 换成真实路径，如 "usercore/user/info"
        return "example/path/info"
    }

    override func requestMethod() -> YTKRequestMethod {
        .GET
    }
}
