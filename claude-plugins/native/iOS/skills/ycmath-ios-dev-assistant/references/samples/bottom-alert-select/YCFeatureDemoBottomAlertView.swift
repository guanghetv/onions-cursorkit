//
//  YCFeatureDemoBottomAlertView.swift
//  YCMath-iOS — 样板间骨架（非工程编译目标）
//
//  Copyright © 光合. All rights reserved.
//
//  用法：复制到业务 View/ 目录，改类名、标题、选项与回调。
//  必须继承 YCBottomAlertBaseView；横竖屏 + 断点用 updateView / BPoint，勿重写蒙层动画。
//  对照工程：YCMyCachesSelectStateAlertView
//

import Foundation
import YCPlatformScreen
import YCPlatformUIKits

/// 底部选项弹框样板：标题 + 列表 + 点选回调（含横竖屏 / 断点）
class YCFeatureDemoBottomAlertView: YCBottomAlertBaseView {

    /// 选中回调（索引, 标题）
    public var selectItemClick: ((Int, String) -> Void)?

    var selectedIndex: Int = 0
    var titles: [String] = []
    var optionButtons: [UIButton] = []

    /// 当前断点（布局用）
    private var currentBreakPoint: YCBreakPointType = YCUIBreakPointTools.shared.currType
    private let orientationObserveId = "YCFeatureDemoBottomAlert_\(UUID().uuidString)"
    private let breakPointObserveId = "YCFeatureDemoBottomAlert_bp_\(UUID().uuidString)"

    public init(frame: CGRect, titles: [String], selectIndex: Int, isPortrait: Bool) {
        super.init(frame: frame, isPortrait: isPortrait)
        self.titles = titles
        self.selectedIndex = selectIndex
        currentBreakPoint = YCUIBreakPointTools.shared.currType
        onCreateUI()
        bindScreenObserves()
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    deinit {
        YCUIBreakPointTools.shared.removeOrientationChangeObserve(identifer: orientationObserveId)
        YCUIBreakPointTools.shared.removeBreakPointChangeObserve(identifer: breakPointObserveId)
    }

    // MARK: - 屏幕监听（弹框展示期间自刷新；宿主也可再调 updateView 级联）

    private func bindScreenObserves() {
        YCUIBreakPointTools.shared
            .addOrientationChangeObserve(identifer: orientationObserveId) { [weak self] orientation in
                guard let self = self, self.superview != nil else { return }
                self.updateView(isPortrait: orientation == .portrait)
            }
        YCUIBreakPointTools.shared
            .addBreakPointChangeObserve(identifer: breakPointObserveId) { [weak self] type in
                guard let self = self, self.superview != nil else { return }
                self.currentBreakPoint = type
                self.updateView(isPortrait: YCUIBreakPointTools.shared.currOrientation == .portrait)
            }
    }

    // MARK: - 搭建

    func onCreateUI() {
        setupBaseUI(title: alertTitleText())
        addOptionsContent()
        updateSelectedStyle()
    }

    /// 标题（onCreate / rebuild 共用，避免横竖屏两处文案不一致）
    func alertTitleText() -> String {
        "选择选项" // TODO: 换标题
    }

    /// 横竖屏 / 断点变化：走基类 rebuild（会重算安全区与 content 宽）
    func updateView(isPortrait: Bool) {
        currentBreakPoint = YCUIBreakPointTools.shared.currType
        rebuildForOrientation(
            isPortrait: isPortrait,
            title: alertTitleText(),
            buildContent: { [weak self] in
                self?.addOptionsContent()
            },
            completion: { [weak self] in
                self?.updateSelectedStyle()
            }
        )
    }

    func addOptionsContent() {
        optionButtons.removeAll()
        let bp = currentBreakPoint
        let headerBottom = max(titleLabel?.bottom ?? 0, closeButton?.bottom ?? 0)
        let gap = BPoint(type: bp, fold: 5, sm: 5, pad_sm: 8, pad_md: 10, pad_lg: 10)
        let contentTop = headerBottom + gap

        let stageH = BPoint(type: bp, fold: 220, sm: 332, pad_sm: 400, pad_md: 480, pad_lg: 420)
        let scroll = UIScrollView(
            frame: CGRect(
                x: 0,
                y: contentTop,
                width: contentView?.width ?? 0,
                height: stageH
            )
        )
        scroll.backgroundColor = .white
        contentView?.addSubview(scroll)
        stageContentView = scroll

        let btnLeft = BPoint(type: bp, fold: 16, sm: 16, pad_sm: 20, pad_md: 24, pad_lg: 24)
        let btnH = BPoint(type: bp, fold: 32, sm: 36, pad_sm: 44, pad_md: 52, pad_lg: 52)
        let btnGap = BPoint(type: bp, fold: 10, sm: 12, pad_sm: 14, pad_md: 18, pad_lg: 18)
        let fontSize = BPoint(type: bp, fold: 13, sm: 14, pad_sm: 16, pad_md: 20, pad_lg: 20)
        let btnWidth = scroll.width - btnLeft * 2.0
        var btnTop = BPoint(type: bp, fold: 12, sm: 16, pad_sm: 20, pad_md: 24, pad_lg: 24)

        for (index, title) in titles.enumerated() {
            let button = UIButton(
                frame: CGRect(x: btnLeft, y: btnTop, width: btnWidth, height: btnH)
            )
            button.setTitle(title, for: .normal)
            button.setTitleColor(UIColor(hexString: "0x393548"), for: .normal)
            button.titleLabel?.font = UIFont(name: SYSTEM_BOLD_FONT, size: fontSize)
            button.tag = index
            button.layer.cornerRadius = 4.0
            button.backgroundColor = UIColor(hexString: "0xf7f7f9")
            button.addTarget(self, action: #selector(itemClick(sender:)), for: .touchUpInside)
            scroll.addSubview(button)
            optionButtons.append(button)
            btnTop = button.bottom + btnGap
        }

        let bottomPad = BPoint(type: bp, fold: 36, sm: 44, pad_sm: 48, pad_md: 52, pad_lg: 52)
            + bottomSafeAreaHeight()
        scroll.contentSize = CGSize(width: scroll.width, height: btnTop + bottomPad)
        contentView?.height = scroll.bottom
    }

    func updateSelectedStyle() {
        for button in optionButtons {
            button.backgroundColor = button.tag == selectedIndex
                ? UIColor(hexString: "0xffd633")
                : UIColor(hexString: "0xf7f7f9")
        }
    }

    @objc func itemClick(sender: UIButton) {
        selectedIndex = sender.tag
        updateSelectedStyle()
        if sender.tag < titles.count {
            selectItemClick?(sender.tag, titles[sender.tag])
        }
        hide()
    }

    override func show(view: UIView) {
        view.backgroundColor = .clear
        // 展示前按当前方向/断点刷一次，避免错位
        updateView(isPortrait: YCUIBreakPointTools.shared.currOrientation == .portrait)
        updateSelectedStyle()
        super.show(view: view)
    }
}
