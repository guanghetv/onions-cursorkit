//
//  YCFeatureDemoPostResponseModel.swift
//  YCMath-iOS — 样板间骨架（可选，非工程编译目标）
//
//  Copyright © 光合. All rights reserved.
//

import UIKit

/// POST 响应 data 模型示例；字段按 YApi 替换
@objc class YCFeatureDemoPostResponseModel: NSObject {

    var userId: String?
    var userName: String?

    override init() {
        super.init()
    }

    @objc init(dict: [String: Any]) {
        super.init()
        userId = dict["userId"] as? String
        userName = dict["userName"] as? String
    }
}

extension YCFeatureDemoPostCMD {

    /// 从统一响应里取 data；结构按项目约定微调
    @objc public func parseResponse() -> YCFeatureDemoPostResponseModel? {
        guard let responseObject = responseObject as? [String: Any],
              let data = responseObject["data"] as? [String: Any] else {
            return nil
        }
        return YCFeatureDemoPostResponseModel(dict: data)
    }
}
