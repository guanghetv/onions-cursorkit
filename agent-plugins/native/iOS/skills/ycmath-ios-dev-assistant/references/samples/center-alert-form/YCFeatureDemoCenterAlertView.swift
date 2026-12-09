//
//  YCFeatureDemoCenterAlertView.swift
//  YCMath-iOS — 样板间骨架（非工程编译目标）
//
//  Copyright © 光合. All rights reserved.
//
//  用法：复制到业务 View/ 目录，改类名、标题、内容区与回调。
//  必须继承 YCCommonCenterAlertBaseView；尺寸/间距用 BPoint 断点，方向变化走基类 updateView。
//  对照工程：YCLearnPaperEmailView；展示复制型见 YCLearnPaperNetDiskView
//

import UIKit
import RxSwift
import RxCocoa
import YCPlatformTools
import YCPlatformScreen
import YCPlatformUIKits

/// 中间弹框样板（输入提交型，含横竖屏 / 断点）
@objcMembers
class YCFeatureDemoCenterAlertView: YCCommonCenterAlertBaseView, UITextFieldDelegate {

    private var disposeBag = DisposeBag()
    private var inputField: UITextField!
    private var actionButton: UIButton!
    private var submitCallback: ((String) -> Void)?

    private var currentBreakPoint: YCBreakPointType = YCUIBreakPointTools.shared.currType
    private let breakPointObserveId = "YCFeatureDemoCenterAlert_bp_\(UUID().uuidString)"

    init(
        isLandscape: Bool,
        submitCallback: @escaping (String) -> Void,
        closeCallback: @escaping () -> Void
    ) {
        self.submitCallback = submitCallback
        super.init(isLandscape: isLandscape, closeCallback: closeCallback)

        // 内容尺寸随断点/方向变化 → 必须重建 body，不能只做居中平移
        keepContentWhenOrientationChanged = false
        currentBreakPoint = YCUIBreakPointTools.shared.currType

        // 基类已监听 orientation；这里补断点（如 Pad 分档变化）
        YCUIBreakPointTools.shared
            .addBreakPointChangeObserve(identifer: breakPointObserveId) { [weak self] type in
                guard let self = self, self.superview != nil else { return }
                self.currentBreakPoint = type
                self.updateView(isLandscape: YCUIBreakPointTools.shared.currOrientation == .landscape)
            }
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    deinit {
        YCUIBreakPointTools.shared.removeBreakPointChangeObserve(identifer: breakPointObserveId)
    }

    // MARK: - 胶水点（覆盖基类钩子）

    override func alertTitle() -> String {
        "输入内容" // TODO: 换标题
    }

    override func alertContentSize() -> CGSize {
        let bp = YCUIBreakPointTools.shared.currType
        currentBreakPoint = bp
        let w = BPoint(type: bp, fold: 327, sm: 327, pad_sm: 420, pad_md: 490, pad_lg: 490)
        let h = BPoint(type: bp, fold: 200, sm: 208, pad_sm: 250, pad_md: 276, pad_lg: 276)
        return CGSize(width: w, height: h)
    }

    override func alertTitleFont() -> UIFont {
        let size = BPoint(
            type: currentBreakPoint,
            fold: 15, sm: 16, pad_sm: 18, pad_md: 24, pad_lg: 24
        )
        return UIFont(name: YCFontDynamicLoader.ycMediumFont, size: size)
            ?? UIFont.systemFont(ofSize: size, weight: .medium)
    }

    override func buildAlertBody(in contentView: UIView) {
        disposeBag = DisposeBag() // 方向/断点重建时丢掉旧订阅
        let bp = YCUIBreakPointTools.shared.currType
        currentBreakPoint = bp

        let contentWidth = Int(contentView.width)
        let leftPad = Int(BPoint(type: bp, fold: 28, sm: 28, pad_sm: 32, pad_md: 36, pad_lg: 36))
        let fieldTopGap = Int(BPoint(type: bp, fold: 28, sm: 36, pad_sm: 36, pad_md: 40, pad_lg: 40))
        let fieldH = Int(BPoint(type: bp, fold: 32, sm: 36, pad_sm: 44, pad_md: 54, pad_lg: 54))
        let fieldFont = BPoint(type: bp, fold: 13, sm: 14, pad_sm: 16, pad_md: 20, pad_lg: 20)
        let btnW = BPoint(type: bp, fold: 110, sm: 120, pad_sm: 150, pad_md: 180, pad_lg: 180)
        let btnH = BPoint(type: bp, fold: 32, sm: 36, pad_sm: 44, pad_md: 50, pad_lg: 50)
        let btnFont = BPoint(type: bp, fold: 14, sm: 16, pad_sm: 18, pad_md: 22, pad_lg: 22)
        let btnTopGap = BPoint(type: bp, fold: 28, sm: 36, pad_sm: 36, pad_md: 40, pad_lg: 40)

        let leftView = UIView(frame: .zero)
        leftView.yc_width = BPoint(type: bp, fold: 10, sm: 10, pad_sm: 10, pad_md: 12, pad_lg: 12)

        let field = UITextField(
            frame: CGRect(
                x: leftPad,
                y: Int(topView.yc_bottom) + fieldTopGap,
                width: contentWidth - leftPad * 2,
                height: fieldH
            )
        )
        field.leftViewMode = .always
        field.leftView = leftView
        field.layer.cornerRadius = bp == .sm || bp == .fold ? 2 : 3
        field.placeholder = "请输入" // TODO
        field.keyboardType = .default
        field.backgroundColor = RGB(r: 247, 247, 249)
        field.font = UIFont(name: YCFontDynamicLoader.ycRegularFont, size: fieldFont)
        field.textColor = RGB(r: 57, 53, 72)
        field.delegate = self
        contentView.addSubview(field)
        self.inputField = field

        let button = UIButton(
            frame: CGRect(
                x: (CGFloat(contentWidth) - btnW) / 2,
                y: field.yc_bottom + btnTopGap,
                width: btnW,
                height: btnH
            )
        )
        button.setTitle("确定", for: .normal) // TODO
        button.titleLabel?.font = UIFont(name: YCFontDynamicLoader.ycSemiboldFont, size: btnFont)
        button.layer.cornerRadius = btnH / 2
        button.layer.masksToBounds = true
        setActionEnabled(false, button: button)
        contentView.addSubview(button)
        self.actionButton = button

        field.rx.text.orEmpty
            .subscribe(onNext: { [weak self] text in
                self?.setActionEnabled(!text.isEmpty, button: button)
            })
            .disposed(by: disposeBag)

        button.rx.tap
            .subscribe(onNext: { [weak self] in
                guard let self = self else { return }
                let text = self.inputField.text ?? ""
                // TODO: 按业务校验；失败可 Toast 后 return
                self.submitCallback?(text)
            })
            .disposed(by: disposeBag)
    }

    private func setActionEnabled(_ enabled: Bool, button: UIButton) {
        button.isEnabled = enabled
        if enabled {
            button.backgroundColor = RGB(r: 255, 214, 51)
            button.setTitleColor(RGB(r: 57, 53, 72), for: .normal)
        } else {
            button.backgroundColor = RGB(r: 239, 238, 243)
            button.setTitleColor(RGB(r: 184, 180, 199), for: .normal)
        }
    }

    // MARK: - 键盘（横屏 / fold 输入时抬升卡片）

    public func textFieldDidBeginEditing(_ textField: UITextField) {
        if isLandscape || currentBreakPoint == .fold {
            keyBoardMovementAnimation(up: true, offset: 80)
        }
    }

    public func textFieldDidEndEditing(_ textField: UITextField) {
        if isLandscape || currentBreakPoint == .fold {
            keyBoardMovementAnimation(up: false, offset: 80)
        }
    }
}
