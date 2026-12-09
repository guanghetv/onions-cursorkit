//
//  YCFeatureDemoVC.swift
//  YCMath-iOS — 样板间骨架（非工程编译目标）
//
//  Copyright © 光合. All rights reserved.
//
//  用法：复制到 YCMath-iOS/VC/<模块>/VC/，改类名、routePattern、标题与行内容。
//  UI 必须集中在 build() 树（对齐 ArkTS），禁止拆成多处 setupXxx 拼装。
//

import Foundation
import SwitchUI
import YCPlatformScreen
import YCPlatformTools
import YCPlatformRouter

@objc(YCFeatureDemoVC)
@objcMembers
class YCFeatureDemoVC: UIViewController, NSSwiftyLoadProtocol, YCRouterHandlerTargetProtocol {

    // MARK: - 布局锚点（供 reloadUI 更新）

    var root: SContainer?
    var navView: UIView?
    var navbarView: UIView?
    var contentHost: UIView?
    var layoutTimes: Int = 0

    let viewModel = YCFeatureDemoVM()

    // MARK: - 路由

    static func swiftyInitialize() {}

    static func routePattern() -> String! {
        "featureDemo" // TODO: 改为真实 pattern → ycmath://yangcong345.com/<pattern>
    }

    public static func swiftyLoad() {
        SwiftyLoad.registerRouterClass(self)
    }

    @objc required init!(routeParameters parameters: [String: Any]!) {
        super.init(nibName: nil, bundle: nil)
        isYCAutoOrientation = YCDeviceOrientation.shared().openAutoOrientation
        viewModel.config(routeParameters: parameters)
    }

    public init() {
        super.init(nibName: nil, bundle: nil)
        isYCAutoOrientation = YCDeviceOrientation.shared().openAutoOrientation
    }

    required public init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    // MARK: - 生命周期

    public override func viewDidLoad() {
        super.viewDidLoad()
        createUI()
        viewModel.loadData { [weak self] in
            self?.reloadUI()
        }
    }

    override func viewWillLayoutSubviews() {
        if isYCAutoOrientation, layoutTimes > 0 {
            reloadUI()
        }
        layoutTimes += 1
    }

    open override var prefersStatusBarHidden: Bool {
        YCUIBreakPointTools.shared.currOrientation == .landscape
    }

    // MARK: - 搭建 / 刷新（createUI 只挂树，结构全在 build）

    func createUI() {
        view.backgroundColor = .white
        let container = build()
        view.addSubview(container)
        container.layout(true)
        root = container
        bindAction()
        bindData()
    }

    /// 横竖屏或安全区变化：更新锚点后 layout；结构大变时可整树重建 build()
    func reloadUI() {
        let statusH = statusBarHeight()
        let navH = navBarHeight()

        root?
            .paddingLeft(leftSafeAreaHeight())
            .paddingRight(rightSafeAreaHeight())

        navView?
            .height(statusH + 44.0)
            .position([.left: leftSafeAreaHeight(), .top: 0.0])

        navbarView?.top(statusH)

        contentHost?
            .height("100%-\(navH)")
            .top(navH)

        root?.layout(true)
    }

    func bindAction() {}

    func bindData() {}

    func statusBarHeight() -> CGFloat {
        isYCPortraitMode ? TopSafeAreaHeight : 0.0
    }

    func navBarHeight() -> CGFloat {
        statusBarHeight() + 44.0
    }
}

// MARK: - SwitchUI 树（UI 写到一块）

extension YCFeatureDemoVC {

    func build() -> SContainer {
        SStack([
            contentComponent(),
            navBarComponent(),
        ])
        .width("100%")
        .height("100%")
        .left(0)
        .top(0)
        .paddingLeft(leftSafeAreaHeight())
        .paddingRight(rightSafeAreaHeight())
    }

    /// 顶栏叠在内容之上（后声明的在上层）
    func navBarComponent() -> SContainer {
        SStack([
            SRow([
                UIImageView(image: UIImage(named: iPad ? "setting_ic_back_ipad" : "setting_ic_back"))
                    .width(iPad ? 36 : 24)
                    .height(iPad ? 36 : 24)
                    .onClick({ [weak self] _ in
                        self?.navigationController?.popViewController(animated: true)
                    })
                    .position([.left: 14.0, .centerY: 22.0]),

                UILabel()
                    .text("功能标题") // TODO: 换标题
                    .font(UIFont(name: SYSTEM_BOLD_FONT, size: iPad ? 20 : 16))
                    .textColor("#3B3B3B")
                    .textAlignment(.center)
                    .width("100%")
                    .height(20.0),
            ])
            .height(44.0)
            .width("100%")
            .top(statusBarHeight())
            .justifyContent(.center)
            .alignContent(.center)
            .callSelf(&navbarView),
        ])
        .height(navBarHeight())
        .width("100%")
        .position([.left: leftSafeAreaHeight(), .top: 0.0])
        .callSelf(&navView)
    }

    func contentComponent() -> SContainer {
        SColumn(
            viewModel.titles.enumerated().map { index, title in
                listRow(title: title, index: index)
            }
        )
        .width("100%")
        .height("100%-\(navBarHeight())")
        .top(navBarHeight())
        /// 纵向内容横屏可能超高：允许纵向滚动
        .scrollType(.scrolly)
        .setVerticalScrollBarHide(true)
        .callSelf(&contentHost)
    }

    /// 标准设置行：左文案 + 右箭头 + 底部分割线
    func listRow(title: String, index: Int) -> SContainer {
        SRow([
            UILabel()
                .text(title)
                .font(UIFont(name: SYSTEM_FONT, size: iPad ? 18 : 16))
                .textColor("#393548")
                .left(20.0),
            SBlank(),
            UIImageView(image: UIImage(named: "account_ic_detail_new"))
                .width(16.0)
                .height(16.0)
                .right(12.0)
                .left(4.0),
            UIView()
                .width("100%-32")
                .height(1.0)
                .backgroundColor("#EFEEF3")
                .position([.left: 20, .bottom: 0]),
        ])
        .height(iPad ? 60 : 54)
        .width("100%")
        .justifyContent(.center)
        .onClick({ [weak self] _ in
            self?.viewModel.didTapItem(at: index)
        })
    }
}
