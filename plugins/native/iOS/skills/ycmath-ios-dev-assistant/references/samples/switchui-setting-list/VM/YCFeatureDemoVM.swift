//
//  YCFeatureDemoVM.swift
//  YCMath-iOS — 样板间骨架（非工程编译目标）
//
//  Copyright © 光合. All rights reserved.
//
//  用法：复制到 YCMath-iOS/VC/<模块>/VM/，改类名与业务字段；勿从零自创结构。
//

import UIKit

/// 设置/列表页 ViewModel：只放数据与业务，不持有 View
final class YCFeatureDemoVM: NSObject {

    /// 列表行文案（替换为真实数据源）
    private(set) var titles: [String] = ["第一项", "第二项"]

    /// 路由入参示例
    var entrySource: String?

    override init() {
        super.init()
    }

    func config(routeParameters parameters: [String: Any]?) {
        entrySource = parameters?["from"] as? String
    }

    func loadData(completion: (() -> Void)? = nil) {
        // TODO: 换成真实 CMD / 本地读取，成功后更新 titles
        completion?()
    }

    func didTapItem(at index: Int) {
        guard titles.indices.contains(index) else { return }
        // TODO: 跳转 / 埋点 / 请求
    }
}
