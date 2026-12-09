---
name: create-login-plugin
description: 创建登录模块插件，基于插件化架构实现登录功能（手机登录、账号登录、第三方登录等）。在用户需要添加新的登录方式、扩展登录功能时使用。触发词：登录插件、新增登录方式、登录功能、Plugin、登录模块。
---

# 创建登录模块插件

为 YCMath-iOS 登录模块创建符合插件化架构规范的登录插件。

## 插件化架构说明

登录模块采用**插件化架构**：
- 每个登录方式（手机登录、账号登录、一键登录等）都是独立的插件
- 插件通过**状态机**进行切换和管理
- 插件支持**断点适配**和**生命周期事件**
- 插件之间互不干扰，易于扩展和维护

## 前置检查

1. **调用 MCP 获取项目规范**：
   - 调用 `user-ycmath` 的 `get_ycmath_project_rules`
   - 调用 `user-switchui` 的 `get_switchui_document`

2. **收集信息**（如果用户未提供）：
   - 插件名称（如：EmailLogin、WechatLogin）
   - 插件功能描述（如：邮箱登录、微信登录）
   - 插件优先级（priority，10000-10999）
   - 响应的登录状态（LoginStatus）
   - 是否需要 ViewModel
   - 是否需要网络请求（CMD）

## 现有插件列表

| 插件名 | Priority | 功能 | 状态 |
|--------|----------|------|------|
| YCLoginV2InitPlugin | 10000 | 初始化插件 | choose |
| YCLoginV2OnekeyLoginPlugin | 10002 | 一键登录 | oneLogin |
| YCLoginV2PhoneLoginPlugin | 10003 | 手机验证码登录 | phone |
| YCLoginV2AccountLoginPlugin | 10004 | 账号密码登录 | account |
| YCLoginV2ThridAccontLoginPlugin | - | 第三方账号登录 | thridAccount |
| YCLoginV2ChooseRoleGradePlugin | - | 选择角色年级 | selectRole |
| YCLoginV2OneBindPhonePlugin | - | 一键绑定手机 | oneBindPhone |
| YCLoginV2PrivacyAgreementPlugin | - | 隐私协议确认 | privacyAgreement |
| YCLoginV2ChooseBCPlugin | - | 选择BC | chooseBC |
| YCLoginV2TeenagePlugin | - | 青少年模式 | teenage |

## 插件目录结构

```
YCMath-iOS/VC/YCLogInModular/Classes/Plugins/[插件名]/
├── Plugin/
│   ├── YCLogin[插件名]Plugin.m         # OC 版本（旧）
│   └── YCLoginV2[插件名]Plugin.swift   # Swift 版本（新）
├── View/
│   ├── YCLogin[插件名]View.m           # OC 视图（旧）
│   └── YCLoginV2[插件名]View.swift     # Swift 视图（新，使用 SwitchUI）
├── VM/                                 # ViewModel（可选）
│   └── YCLogin[插件名]VM.m
├── CMD/                                # 网络请求（可选）
│   └── YC[功能]CMD.swift
└── Model/                              # 数据模型（可选）
    └── YC[功能]Model.swift
```

## 创建步骤

### 1. 创建插件主类（Plugin）

**基础模板**：

```swift
//
//  YCLoginV2[插件名]Plugin.swift
//  YCLogInModular
//
//  Created by [作者] on [日期].
//

import Foundation
import UIKit
import SwitchUI
import YCPlatformTools
import YCPlatformScreen
import YCPlatformUIKits
import YCPlatformRouter
import YCPlatformBrowser
import YCPlatformDiagnosis
import YCPlatformDataTrack
import ReactiveCocoa

@objc(YCLoginV2[插件名]Plugin)
@objcMembers public class YCLoginV2[插件名]Plugin: YCPluginUIBasePlugin {
    
    // MARK: - 属性
    
    /// 内容视图
    private var contentView: YCLoginV2[插件名]View?
    
    /// ViewModel
    private var viewModel: YCLogin[插件名]VM?
    
    /// 登录ViewModel
    private var loginViewModel: YCLoginCommonViewModel?
    
    /// 页面是否初始化成功
    private var isInitSuccess: Bool = false
    
    /// 是否初始化视图
    private var isInitView: Bool = false
    
    // MARK: - 初始化
    
    init() {
        super.init(priority: [优先级], pluginDesc: "YCLoginV2[插件名]Plugin")
    }
    
    deinit {
        print("YCLoginV2[插件名]Plugin 释放")
    }
    
    // MARK: - 私有方法
    
    /// 设置视图
    private func setupViews() {
        
        if isInitView {
            return
        }
        
        isInitView = true
        
        viewModel = YCLogin[插件名]VM()
        loginViewModel = YCLoginCommonViewModel()
        
        contentView = YCLoginV2[插件名]View(frame: self.container.bounds)
        
        // 绑定数据和事件
        bindData()
        bindAction()
    }
    
    /// 绑定数据
    private func bindData() {
        // 数据绑定逻辑
    }
    
    /// 绑定事件
    private func bindAction() {
        // 事件绑定逻辑
    }
}

// MARK: - YCPluginUIStateEvents & YCLoginServiceEvents

extension YCLoginV2[插件名]Plugin: YCPluginUIStateEvents, YCLoginServiceEvents {
    
    /// 状态改变
    public func onStateChange(state: String, param: [String: Any]?) {
        
        // 非目标状态时隐藏视图
        guard state == "\(LoginStatus.[状态名].rawValue)" else {
            contentView?.isHidden = true
            return
        }
        
        contentView?.isHidden = false
        
        // 数据埋点
        YCDataTrack.event("popup_[页面埋点名]", category: "site")
        
        // 创建视图
        setupViews()
        
        // 触发断点适配
        onBreakPointChange(type: "\(YCUIBreakPointTools.shared.currType.rawValue)")
        
        // 绑定到容器
        (self.container.toolView(LoginV2FV) as? YCLoginV2ContainerView)?.bindView(self.contentView, animate: true)
        
        // 显示/隐藏返回按钮
        if let backButton = self.container.toolView("LoginBackButton") as? UIButton {
            backButton.isHidden = false
        }
    }
    
    /// 容器布局变化
    public func onLoginContainerLayoutEvent() {
        
        guard service.currentState == "\(LoginStatus.[状态名].rawValue)" else {
            return
        }
        
        onBreakPointChange(type: "\(YCUIBreakPointTools.shared.currType.rawValue)")
    }
    
    /// 断点变化
    public func onBreakPointChange(type: String) {
        
        guard service.currentState == "\(LoginStatus.[状态名].rawValue)" else {
            return
        }
        
        guard let pointType = YCBreakPointType(rawValue: Int(type) ?? 0),
              let contentView = contentView else {
            return
        }
        
        // 更新动画视图位置
        var animationView: YCLoginV2AnimationView? = self.container.toolView(LoginV2AnimationView) as? YCLoginV2AnimationView
        animationView?.updateLayout(pointType: type)
        
        // 根据断点类型设置布局
        updatePosition(pointType: pointType)
    }
    
    /// 更新位置
    private func updatePosition(pointType: YCBreakPointType) {
        
        guard let contentView = contentView else { return }
        
        let animationView = self.container.toolView(LoginV2AnimationView) as? YCLoginV2AnimationView
        
        // 根据断点调整布局
        switch pointType {
        case .fold:
            // 手机横屏：左右布局
            animationView?.yc_centerX = self.container.width / 2 / 2
            animationView?.yc_centerY = self.container.height / 2
            
            contentView.yc_left = self.container.width / 2 + 20
            contentView.yc_centerY = self.container.height / 2
            break
            
        case .sm:
            // 手机竖屏：上下布局
            animationView?.yc_centerX = self.container.width / 2
            animationView?.yc_top = PortraitNavigationBarHeight
            
            contentView.yc_centerX = self.container.width / 2
            contentView.yc_bottom = self.container.height - BottomSafeAreaHeight - 20
            break
            
        case .pad_sm, .pad_md:
            // iPad 竖屏：上下布局
            animationView?.yc_centerX = self.container.width / 2
            animationView?.yc_top = PortraitNavigationBarHeight
            
            contentView.yc_centerX = self.container.width / 2
            contentView.yc_bottom = self.container.height - BottomSafeAreaHeight - 50
            break
            
        case .pad_lg:
            // iPad 横屏：左右布局
            animationView?.yc_left = (self.container.width - 800) / 2
            animationView?.yc_centerY = self.container.height / 2
            
            contentView.yc_left = animationView?.yc_right ?? 0 + 50
            contentView.yc_centerY = self.container.height / 2
            break
        }
    }
    
    /// 键盘将要弹出
    public func onKeyboardWillShow() {
        // 处理键盘弹出
    }
    
    /// 键盘将要隐藏
    public func onKeyboardWillHide() {
        // 处理键盘隐藏
    }
}
```

### 2. 创建视图类（View）

**使用 SwitchUI 创建视图**：

```swift
//
//  YCLoginV2[插件名]View.swift
//  YCLogInModular
//
//  Created by [作者] on [日期].
//

import UIKit
import SwitchUI
import YCPlatformScreen
import YCPlatformTools
import YCPlatformUIKits

/// [插件功能]视图
class YCLoginV2[插件名]View: UIView {
    
    // MARK: - UI 组件
    
    /// 标题 Label
    lazy var titleLabel: UILabel = {
        let label = UILabel()
        label.text = "标题文本"
        label.font = UIFont(name: SYSTEM_BOLD_FONT, size: 20)
        label.textColor = UIColor(hexString: "#393548")
        label.textAlignment = .center
        return label
    }()
    
    /// 输入框
    lazy var inputField: YCLoginInputTextField = {
        let field = YCLoginInputTextField()
        field.placeholder = "请输入"
        return field
    }()
    
    /// 按钮
    lazy var actionButton: YCLoginModularButton = {
        let button = YCLoginModularButton()
        button.setTitle("确定", for: .normal)
        button.setButtonStyle(style: .yellow)
        return button
    }()
    
    // MARK: - 回调闭包
    
    /// 按钮点击回调
    var buttonClickBlock: (() -> Void)?
    
    // MARK: - 初始化
    
    override init(frame: CGRect) {
        super.init(frame: frame)
        
        setupUI()
    }
    
    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }
    
    // MARK: - UI 设置
    
    private func setupUI() {
        self.backgroundColor = .clear
        
        let container = build()
        self.addSubview(container)
        container.layout(true)
    }
    
    /// 构建UI
    private func build() -> SContainer {
        SColumn([
            // 标题
            titleLabel
                .width("100%")
                .height(20),
            
            // 输入框
            inputField
                .width("100%")
                .height(50)
                .top(30),
            
            // 按钮
            actionButton
                .width("100%")
                .height(48)
                .cornerRadius(24)
                .top(40)
                .onClick({ [weak self] _ in
                    self?.buttonClickBlock?()
                }),
        ])
        .width("100%")
        .alignItems(.center)
    }
}
```

### 3. 创建 ViewModel（如需要）

**OC 版本模板**（项目中 VM 多为 OC）：

```objc
//
//  YCLogin[插件名]VM.h
//  YCLogInModular
//
//  Created by [作者] on [日期].
//

#import <Foundation/Foundation.h>
#import <ReactiveCocoa/ReactiveCocoa.h>

NS_ASSUME_NONNULL_BEGIN

/// [插件功能] ViewModel
@interface YCLogin[插件名]VM : NSObject

/// 数据属性
@property (nonatomic, copy) NSString *data;

/// 获取数据
- (RACSignal *)signalForData:(NSDictionary *)param;

@end

NS_ASSUME_NONNULL_END
```

```objc
//
//  YCLogin[插件名]VM.m
//  YCLogInModular
//
//  Created by [作者] on [日期].
//

#import "YCLogin[插件名]VM.h"
#import "YCPlatformNetwork.h"

@implementation YCLogin[插件名]VM

- (instancetype)init {
    self = [super init];
    if (self) {
        // 初始化
    }
    return self;
}

/// 获取数据
- (RACSignal *)signalForData:(NSDictionary *)param {
    return [RACSignal createSignal:^RACDisposable * _Nullable(id<RACSubscriber>  _Nonnull subscriber) {
        
        // 创建网络请求
        YC[功能]CMD *cmd = [[YC[功能]CMD alloc] init];
        
        [cmd startWithCompletionBlockWithSuccess:^(__kindof YTKBaseRequest * _Nonnull request) {
            // 成功
            [subscriber sendNext:request.responseObject];
            [subscriber sendCompleted];
        } failure:^(__kindof YTKBaseRequest * _Nonnull request) {
            // 失败
            [subscriber sendError:request.error];
        }];
        
        return [RACDisposable disposableWithBlock:^{
            [cmd stop];
        }];
    }];
}

@end
```

### 4. 创建网络请求（CMD，如需要）

参考 `create-http-command` skill 创建标准的 CMD 类。

## 核心协议实现

### YCPluginUIStateEvents

插件状态事件协议：

```swift
/// 状态改变
public func onStateChange(state: String, param: [String: Any]?)

/// 断点变化
public func onBreakPointChange(type: String)
```

### YCLoginServiceEvents

登录服务事件协议：

```swift
/// 返回按钮事件
@objc optional func onBackButtonEvent()

/// 重置窗口大小
@objc optional func onResetFrameEvent()

/// 容器布局变化
@objc optional func onLoginContainerLayoutEvent()

/// 键盘将要弹出
@objc optional func onKeyboardWillShow()

/// 键盘将要隐藏
@objc optional func onKeyboardWillHide()
```

## 登录状态枚举

```swift
public enum LoginStatus: Int {
    case choose = 0         // 选择登录方式
    case oneLogin           // 一键登录
    case phone              // 手机验证码登录
    case account            // 账号密码登录
    case thridAccount       // 第三方账号登录
    case selectRole         // 选择角色年级
    case oneBindPhone       // 一键绑定手机
    case privacyAgreement   // 隐私协议
    case chooseBC           // 选择BC
    case teenage            // 青少年模式
}
```

## 状态机切换

### 切换到其他状态

```swift
// 切换到手机登录
self.service.changeStateMachine(
    state: "\(LoginStatus.phone.rawValue)",
    param: [:]
)

// 带参数切换
self.service.changeStateMachine(
    state: "\(LoginStatus.selectRole.rawValue)",
    param: [
        "from": "phoneLogin",
        "userName": userName
    ]
)
```

### 获取当前状态

```swift
let currentState = self.service.currentState
let lastState = self.service.lastState
```

## 断点适配实现

### 在 onBreakPointChange 中处理

```swift
public func onBreakPointChange(type: String) {
    
    guard service.currentState == "\(LoginStatus.[状态名].rawValue)" else {
        return
    }
    
    guard let pointType = YCBreakPointType(rawValue: Int(type) ?? 0),
          let contentView = contentView else {
        return
    }
    
    // 更新动画视图
    var animationView: YCLoginV2AnimationView? = self.container.toolView(LoginV2AnimationView) as? YCLoginV2AnimationView
    animationView?.updateLayout(pointType: type)
    
    // 根据断点调整布局
    switch pointType {
    case .fold:
        // 手机横屏：左右布局
        contentView.yc_left = self.container.width / 2 + 20
        contentView.yc_centerY = self.container.height / 2
        
    case .sm:
        // 手机竖屏：上下布局
        contentView.yc_centerX = self.container.width / 2
        contentView.yc_bottom = self.container.height - BottomSafeAreaHeight - 20
        
    case .pad_sm, .pad_md:
        // iPad 竖屏
        contentView.yc_centerX = self.container.width / 2
        contentView.yc_bottom = self.container.height - BottomSafeAreaHeight - 50
        
    case .pad_lg:
        // iPad 横屏：左右布局
        contentView.yc_left = (self.container.width + 400) / 2
        contentView.yc_centerY = self.container.height / 2
    }
}
```

### 使用 BPoint 函数

```swift
// 在视图中使用断点数值
let fontSize = BPoint(
    type: breakType,
    fold: 16,   // 手机横屏
    sm: 20,     // 手机竖屏
    pad_sm: 24, // iPad 竖屏小
    pad_md: 24, // iPad 竖屏中
    pad_lg: 24  // iPad 横屏大
)

UILabel()
    .font(UIFont(name: SYSTEM_BOLD_FONT, size: fontSize))
    .text("标题")
```

## 动画视图集成

### 注入底部视图

```swift
animationView?.injectBottomView = { [weak self] breakType in
    
    let view = SColumn([
        UILabel()
            .text("登录方式标题")
            .font(UIFont(name: SYSTEM_BOLD_FONT, size: BPoint(type: breakType, fold: 20, sm: 20, pad_sm: 24, pad_md: 24, pad_lg: 24)))
            .textAlignment(.center)
            .width("100%")
            .height(BPoint(type: breakType, fold: 20, sm: 20, pad_sm: 24, pad_md: 24, pad_lg: 24))
            .bottom(BPoint(type: breakType, fold: 0, sm: 30, pad_sm: 30, pad_md: 30, pad_lg: 30))
    ])
    .width(BPoint(type: breakType, fold: 305, sm: 315, pad_sm: 398, pad_md: 398, pad_lg: 398))
    
    view.layout(true)
    return view
}

// 切换动画类型
animationView?.changeAnimationType(type: .lottieAndBottomView, isAnimation: false)
```

## 容器工具视图

### 获取共享视图

```swift
// 获取登录容器
let frameView = self.container.toolView(LoginV2FV) as? YCLoginV2ContainerView

// 获取动画视图
let animationView = self.container.toolView(LoginV2AnimationView) as? YCLoginV2AnimationView

// 获取返回按钮
let backButton = self.container.toolView("LoginBackButton") as? UIButton

// 获取试用按钮
let tryButton = self.container.toolView(LoginV2TryButton) as? UIButton

// 获取跳过按钮
let jumpButton = self.container.toolView(LoginV2JumpButton) as? UIButton
```

### 注册视图到容器

```swift
// 注册视图供其他插件使用
self.container.registerView(myView, name: "MyCustomView")
```

## 数据埋点

### 页面曝光埋点

```swift
YCDataTrack.event("popup_[页面名]", category: "site")
```

### 按钮点击埋点

```swift
YCDataTrack.event("click_[页面名]_Button",
                  category: "site",
                  eventValue: [
                    "button": "buttonName"
                  ])
```

### 带 sessionId 埋点

```swift
YCDataTrack.event("enter_BasicInformationSignPage",
                  category: "site",
                  eventValue: [
                    "sessionId": YCLogInPreference.shared().sessionId ?? ""
                  ])
```

## 关键路径日志

```swift
// 开发阶段日志
YCLog.dev_info(withEventPoint: "clickLoginButton", 
               category: "Login", 
               content: "点击登录按钮")
```

## 网络请求处理

### RxSwift/ReactiveCocoa 方式

```swift
viewModel?.signalForLogin(param)
    .subscribeNext { [weak self] result in
        guard let self = self, let dict = result as? [String: Any] else { return }
        self.handleLoginSuccess(dict)
    } error: { [weak self] error in
        self?.handleLoginError(error)
        YCLoading.hide(for: self?.container, hideAfter: 2)
    }
```

### 检查网络状态

```swift
// 无网络检测
guard YCReachabilityManager.shared().isReachable else {
    YCLoading.showToast(on: container, text: "咦～和洋葱星球断开连接了！请检查网络哦！", hideAfter: 3.0)
    return
}
```

## 加载提示

```swift
// 全屏加载
YCLoading.showFullScreenModalLoadingOnWindow()
YCLoading.showFullScreenModalLoading(on: self.container)

// Toast 提示
YCLoading.showToast(on: container, text: "提示信息", hideAfter: 2.0)

// 隐藏加载
YCLoading.hide(for: self.container, hideAfter: 2)
```

## 协议弹窗处理

### 显示隐私协议提示

```swift
/// 显示用户协议提示
private func showUserAgreeAlertView() {
    let alert = YCLoginV2AgreePrivateView()
    alert.show()
    
    alert.agreeBlock = { [weak self] in
        // 用户同意
        self?.contentView?.checkBox.isSelected = true
        self?.contentView?.isAgreed = true
    }
}
```

### 协议点击跳转

```swift
// 跳转到协议页面
if value == "《用户协议》" {
    YCWebpageConfigTool.shareInstance.jumpPage(
        YCWebConfigPageName.kPageAgreementUser,
        param: ["rotation": "auto"]
    )
} else if value == "《隐私政策》" {
    YCWebpageConfigTool.shareInstance.jumpPage(
        YCWebConfigPageName.kPagePolicyPrivacy,
        param: ["rotation": "auto"]
    )
}
```

## 插件优先级规则

优先级越小，插件越先执行：

- **10000**: InitPlugin（初始化插件，必须最先执行）
- **10001-10009**: 核心登录插件（一键登录、手机登录、账号登录等）
- **10010-10099**: 辅助插件（选择角色、绑定手机等）
- **10100+**: 其他功能插件

**建议优先级分配**：
- 主要登录方式：10002-10005
- 注册流程：10010-10020
- 绑定流程：10021-10030
- 其他功能：10031+

## 常用工具类

### YCLogInPreference

```swift
// 获取上次登录账号
YCLogInPreference.shared().lastLoginAccount

// 获取上次登录类型
YCLogInPreference.shared().lastLoginType

// 获取 sessionId
YCLogInPreference.shared().sessionId
```

### YCUserFactory

```swift
// 获取用户管理器
let userManager = YCUserFactory.returnUserManager()

// 判断是否登录
let isLogin = userManager.isUserHasLogin()

// 请求用户信息
userManager.requestUserInfoSignal()
```

### 动画视图切换

```swift
// 替换动画
animationView?.replaceAnimate(lottieName: "loginv2_lottie_one_login", isLoop: true) { isSuc in
    print("动画加载完成")
}

// 切换动画类型
public enum YCLoginAnimationViewType {
    case none                    // 无动画
    case lottieOnly              // 仅动画
    case lottieAndBottomView     // 动画+底部视图
}

animationView?.changeAnimationType(type: .lottieAndBottomView, isAnimation: true)
```

## 注意事项

1. **中文注释**：关键逻辑添加中文注释
2. **内存管理**：使用 `[weak self]` 避免循环引用
3. **状态检查**：在事件方法中检查当前状态
4. **deinit**：打印释放日志，便于调试
5. **懒加载**：UI 组件使用懒加载
6. **优先级**：选择合适的优先级，避免冲突
7. **协议实现**：必须实现 `YCPluginUIStateEvents` 和 `YCLoginServiceEvents`
8. **数据埋点**：添加页面曝光和按钮点击埋点
9. **网络检查**：发起请求前检查网络状态
10. **视图复用**：通过 `isInitView` 标记防止重复初始化

## 常见插件模式

### 模式1：输入表单型（手机登录、账号登录）

```swift
- setupViews()           // 创建输入框、按钮等
- bindData()             // 监听输入变化，更新按钮状态
- bindAction()           // 绑定按钮点击事件
- handleLogin()          // 处理登录逻辑
- updateLoginButtonState() // 更新登录按钮状态
```

### 模式2：选择型（选择角色年级、选择BC）

```swift
- setupViews()           // 创建选择列表
- bindData()             // 加载选项数据
- handleSelection()      // 处理选择事件
- confirmSelection()     // 确认选择，切换下一状态
```

### 模式3：展示型（隐私协议、初始化）

```swift
- setupViews()           // 创建展示内容
- handleAction()         // 处理用户操作（同意、跳过等）
- navigateNext()         // 跳转到下一状态
```

## 键盘处理

### 监听键盘弹出/隐藏

```swift
/// 键盘将要弹出
public func onKeyboardWillShow() {
    
    if YCUIBreakPointTools.shared.currType == .fold {
        return  // 横屏不处理
    }
    
    guard let animationView = self.container.toolView(LoginV2AnimationView) as? YCLoginV2AnimationView,
          let contentView = self.contentView else {
        return
    }
    
    UIView.animate(withDuration: 0.5) {
        // 动画视图移出屏幕
        animationView.yc_top = -animationView.yc_height - 100
        
        // 内容视图上移
        contentView.yc_top = 100
        contentView.yc_centerX = self.container.width / 2
    }
}

/// 键盘将要隐藏
public func onKeyboardWillHide() {
    
    if YCUIBreakPointTools.shared.currType == .fold {
        return
    }
    
    UIView.animate(withDuration: 0.5) {
        // 恢复到初始位置
        let pointType = YCUIBreakPointTools.shared.currType
        self.updatePosition(pointType: pointType)
    }
}
```

## 完整示例

**用户请求**："创建一个邮箱登录插件"

**创建文件**：
```
YCMath-iOS/VC/YCLogInModular/Classes/Plugins/EmailLogin/
├── Plugin/
│   └── YCLoginV2EmailLoginPlugin.swift
├── View/
│   └── YCLoginV2EmailLoginView.swift
└── VM/
    ├── YCLoginEmailVM.h
    └── YCLoginEmailVM.m
```

**插件配置**：
- Priority: 10005
- 状态: LoginStatus.emailLogin (需要添加新状态)
- 功能: 邮箱地址 + 密码登录

**核心功能**：
- 邮箱格式验证
- 密码输入
- 登录按钮状态管理
- 支持横竖屏适配
- 数据埋点
- 网络请求处理

## 创建流程

1. 调用 MCP 获取最新规范和文档
2. 确认插件信息（名称、功能、优先级、状态）
3. 创建插件目录结构
4. 创建插件主类（Plugin）
5. 创建视图类（View，使用 SwitchUI）
6. 如需要，创建 ViewModel（OC）
7. 如需要，创建网络请求（CMD）
8. 实现协议方法（onStateChange、onBreakPointChange）
9. 实现断点适配逻辑
10. 添加数据埋点和日志
11. 验证代码可编译
12. 提示如何注册和使用插件

## 插件注册（重要）

创建完插件后，需要在登录模块中注册：

```swift
// 在登录 Service 或 Manager 中注册插件
let emailPlugin = YCLoginV2EmailLoginPlugin()
service.registerPlugin(emailPlugin)
```

**注册位置**通常在：
- `YCLogInModular/Classes/Common/` 目录下的服务管理类
- 或在初始化插件（YCLoginV2InitPlugin）中批量注册
