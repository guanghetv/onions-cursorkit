---
name: create-healthkit-endpoint
description: 创建健康检查端点（HealthKit Endpoint），用于监控应用服务的健康状态和生命周期事件。在用户需要添加服务健康监控、创建端点检查、监听应用事件时使用。触发词：健康端点、健康检查、HealthKit、端点监控、服务健康状态。
---

# 创建健康检查端点

为 YCMath-iOS 项目创建健康检查端点，监控应用服务的健康状态。

## 什么是健康检查端点

健康检查端点（HealthKit Endpoint）用于：
- 监控特定服务/功能的健康状态
- 响应应用生命周期事件（登录、进入页面、网络变化等）
- 定时检查服务状态
- 支持强制拉取和网络重连

## 前置检查

1. **调用 MCP 获取项目规范**：
   - 调用 `user-ycmath` 的 `get_ycmath_project_rules`

2. **收集信息**（如果用户未提供）：
   - 端点名称（如：YCHealthKitPayment）
   - 监控的服务/功能描述（如：支付服务健康状态）
   - 需要响应的生命周期事件
   - 是否需要定时检查
   - 检查逻辑（调用什么接口或检查什么状态）

## 端点文件放置

所有健康检查端点放在：
```
YCMath-iOS/Utils/YCHealthKit/YC端点名.swift
```

## 创建步骤

### 1. 创建端点类

基础模板：

```swift
//
//  YC端点名.swift
//  YCMath-iOS
//
//  Created by [作者] on [日期].
//  Copyright © [年份] 光合. All rights reserved.
//

import Foundation
import YCPlatformManagers
import YCPlatformDataShared

///  ---------------------------------------------------------------
///  [端点功能描述]
///  调用时机：1.[时机1] 2.[时机2] 3.[时机3]
///  -------------------------------------------------------------------------------------------

/// [端点功能描述]
@objc(YC端点名)
@objcMembers public class YC端点名: YCHealthKitBaseCronTab {
    
    /// 当前健康状态
    var isHealth: Bool = false
    /// 健康信息
    var headthInfo: String = ""
    /// 当前处理事件
    var currentDealEvent: HealthEventKeys = .InitApp
    /// 当前是否正在请求
    var isRequesting: Bool = false
    /// 是否正在强制定时拉取请求
    var isForceFetch: Bool = false
    
    override init(name: String) {
        super.init(name: name)
        
        // 如果需要定时检查，添加定时器
        // self.setTimerEvent(minuteIntervel: 10)
    }
    
    /// 当前的健康状态
    /// - Returns: (服务名称, 健康状态, 说明)
    public override func healthState() -> (String, Bool, String) {
        return (name, isHealth, headthInfo)
    }
    
    /// 接收App生命周期事件
    /// - Parameters:
    ///   - eventKey: 事件key
    ///   - callback: 回调
    public override func onReceive(eventKey: HealthEventKeys, _ callback: ((String, Any) -> ())?) {
        switch eventKey {
        case .InitAndHaveInternet:
            // 初始化且有网络
            self.checkHealth(eventKey, isForceFetch: false, callback: nil)
            break
        case .LoginOrRegisterSuccess:
            // 登录/注册成功
            self.checkHealth(eventKey, isForceFetch: true, callback: callback)
            break
        case .NetworkReconnect:
            // 网络重连
            if self.isForceFetch {
                self.checkHealth(eventKey, isForceFetch: false, callback: nil)
            }
            break
        default:
            break
        }
    }
    
    /// Timer周期触发
    public override func onTimerAction() {
        self.checkHealth(.HealthTimerAction, isForceFetch: false, callback: nil)
    }
    
    /// 开始强制拉取
    func startForceFetch() {
        self.isForceFetch = true
        self.setTimerEvent(minuteIntervel: 1)
    }
    
    /// 结束强制拉取
    func stopForceFetch() {
        self.isForceFetch = false
        self.setTimerEvent(minuteIntervel: 0)
    }
   
    /// 健康检查
    /// - Parameters:
    ///   - eventKey: 生命周期事件key
    ///   - isForceFetch: 是否强制拉取
    ///   - callback: 回调
    func checkHealth(_ eventKey: HealthEventKeys, isForceFetch: Bool, callback: ((String, Any) -> ())?) {
        self.currentDealEvent = eventKey
        
        // 无网络不进行请求
        if YCHealthKitManager.shared.netState == "none" {
            if isForceFetch {
                self.startForceFetch()
                return
            } else {
                if let callback = callback {
                    callback(self.name, ["status": "failed"])
                }
                return
            }
        }
        
        // 防止重复请求
        if isRequesting == false {
            isRequesting = true
        } else {
            if isForceFetch == true {
                self.startForceFetch()
            }
            return
        }
        
        // 执行健康检查逻辑
        performHealthCheck(eventKey, callback: callback)
    }
    
    /// 执行具体的健康检查逻辑
    private func performHealthCheck(_ eventKey: HealthEventKeys, callback: ((String, Any) -> ())?) {
        // TODO: 在这里实现具体的健康检查逻辑
        // 例如：调用网络请求、检查本地状态等
        
        // 成功示例
        self.isRequesting = false
        self.isHealth = true
        self.headthInfo = ""
        callback?(self.name, ["status": "success"])
        self.stopForceFetch()
        
        // 失败示例
        // self.isRequesting = false
        // self.isHealth = false
        // self.headthInfo = "生命周期：\(eventKey.rawValue), 检查失败原因"
        // callback?(self.name, ["status": "failed"])
    }
}
```

### 2. 常见生命周期事件

```swift
public enum HealthEventKeys: String {
    case InitApp                    // 初始化App
    case InitAndHaveInternet        // 初始化且有网络
    case LoginOrRegisterSuccess     // 登录/注册成功
    case EnterLearnTab              // 进入学习Tab
    case EnterMyTab                 // 进入我的Tab
    case AppDidBecomeActive         // App进入前台
    case AppWillResignActive        // App将要挂起
    case AppWillTerminate           // App将要退出
    case NetworkReconnect           // 网络重连
    case VideoOpen                  // 播放器打开
    case VideoClose                 // 播放器关闭
    case PayClassSuccess            // 支付成功
    case BindPhoneSuccess           // 绑定手机号成功
    case UserSettingUpdate          // 用户设置更新
    case RikiRefreshMe              // Riki刷新用户信息
    case RikiRefreshVip             // Riki刷新VIP信息
    case OldBridgeRefreshMe         // 旧桥刷新用户信息
    case OldBridgeRefreshVip        // 旧桥刷新VIP信息
    case VideoVipPlugin             // 视频VIP插件
    case VideoUserChance            // 视频使用体验机会
    case VideoSevenVip              // 视频领取7天VIP
    case VideoBuyVipSuccess         // 视频购买VIP成功
    case SetPasswordSuccess         // 设置密码成功
    case SetUserRoleSuccess         // 设置用户身份成功
    case QRCodeLogin                // 扫码登录
    case MessageCenterUpdate        // 消息中心更新
    case EnterSchoolPK              // 进入校园PK
    case HealthTimerAction          // 定时器触发
    case NOXKey                     // 播放器无密钥
    case UNLogin                    // 退出登录
}
```

### 3. 端点类型和示例

#### 类型1：定时检查型端点

**适用场景**：需要周期性检查的服务（如开关配置、系统状态）

**示例**：YCHealthKitSwitch（远程开关检查）

```swift
override init(name: String) {
    super.init(name: name)
    
    // 添加定时触发器（每10分钟检查一次）
    if YCEnvironmentalConfig.isBackDoorMode {
        self.setTimerEvent(minuteIntervel: 1)  // 测试环境1分钟
    } else {
        self.setTimerEvent(minuteIntervel: 10) // 正式环境10分钟
    }
}

public override func onTimerAction() {
    self.checkHealth(.HealthTimerAction, isForceFetch: false, callback: nil)
}
```

#### 类型2：事件驱动型端点

**适用场景**：只在特定事件触发时检查（如用户信息、VIP状态）

**示例**：YCHealthKitUserInfo（用户信息更新）

```swift
public override func onReceive(eventKey: HealthEventKeys, _ callback: ((String, Any) -> ())?) {
    switch eventKey {
    case .LoginOrRegisterSuccess:
        self.updateUserInfo(eventKey, isForceFetch: true, callback: callback)
    case .EnterMyTab:
        self.updateUserInfo(eventKey, isForceFetch: false, callback: nil)
    case .AppDidBecomeActive:
        self.updateUserInfo(eventKey, isForceFetch: false, callback: nil)
    case .BindPhoneSuccess:
        self.updateUserInfo(eventKey, isForceFetch: false, callback: nil)
    default:
        break
    }
}
```

#### 类型3：计时器型端点

**适用场景**：需要精确计时的功能（如社区使用时长限制）

**示例**：YCHealthKitCommunityCheck（社区时长检查）

```swift
// 定时器走的时间
var totalCount: Int = 0
// 本地时间
var localTime: Int = 0
// 限制使用时间
var limitTime: Int = 0

// 使用 RACDisposable 实现精确计时
var timer: RACDisposable?

func startTimer() {
    timer = RACSignal.interval(1.0, on: RACScheduler.mainThread())
        .subscribeNext { [weak self] _ in
            guard let self = self else { return }
            self.totalCount += 1
            // 检查是否超时
            if self.totalCount >= self.limitTime {
                self.handleTimeout()
            }
        }
}

func pauseTimer() {
    timer?.dispose()
    timer = nil
}
```

### 4. 健康检查逻辑模式

#### 模式1：网络请求型

```swift
func performHealthCheck(_ eventKey: HealthEventKeys, callback: ((String, Any) -> ())?) {
    // 调用网络请求
    let cmd = YC某接口CMD()
    cmd.startWithCompletionBlock { [weak self] request in
        guard let self = self else { return }
        // 请求成功
        self.isRequesting = false
        self.isHealth = true
        self.headthInfo = ""
        callback?(self.name, ["status": "success"])
        self.stopForceFetch()
    } failure: { [weak self] request in
        guard let self = self else { return }
        // 请求失败
        self.isRequesting = false
        self.isHealth = false
        self.headthInfo = "生命周期：\(eventKey.rawValue), 检查失败"
        callback?(self.name, ["status": "failed"])
    }
}
```

#### 模式2：RxSwift 异步型

```swift
func performHealthCheck(_ eventKey: HealthEventKeys, callback: ((String, Any) -> ())?) {
    YCUserFactory.returnUserManager().requestUserInfoSignal()
        .subscribeNext { [weak self] result in
            guard let self = self else { return }
            // 成功
            self.isRequesting = false
            self.isHealth = true
            self.headthInfo = ""
            callback?(self.name, ["status": "success"])
            self.stopForceFetch()
        } error: { [weak self] error in
            guard let self = self else { return }
            // 失败
            self.isRequesting = false
            self.isHealth = false
            self.headthInfo = "生命周期：\(eventKey.rawValue), 检查失败"
            callback?(self.name, ["status": "failed"])
        }
}
```

#### 模式3：本地状态检查型

```swift
func performHealthCheck(_ eventKey: HealthEventKeys, callback: ((String, Any) -> ())?) {
    // 检查本地状态
    let isServiceAvailable = checkLocalServiceStatus()
    
    self.isRequesting = false
    if isServiceAvailable {
        self.isHealth = true
        self.headthInfo = ""
        callback?(self.name, ["status": "success"])
    } else {
        self.isHealth = false
        self.headthInfo = "生命周期：\(eventKey.rawValue), 服务不可用"
        callback?(self.name, ["status": "failed"])
    }
}
```

## 现有端点参考

### YCHealthKitUserInfo
**功能**：用户信息更新端点
**调用时机**：
1. 登录/注册成功
2. 进入我的页面
3. 进入前台
4. 绑定手机号成功
5. 扫描二维码登录
6. 用户设置更新

### YCHealthKitVipInfo
**功能**：VIP信息更新端点
**调用时机**：
1. 登录/注册成功
2. 进入学习Tab
3. 进入我的Tab
4. 支付成功
5. 播放器使用体验机会
6. 设置密码/身份成功

### YCHealthKitSwitch
**功能**：远程开关端点
**调用时机**：
1. 初始化且有网络
2. 登录成功
3. 进入学习Tab
4. 定时检查（每10分钟）

### YCHealthKitSalt
**功能**：Salt密钥更新端点
**调用时机**：
1. 初始化且有网络
2. 进入学习Tab
3. 播放器无密钥时

### YCHealthKitCommunityCheck
**功能**：社区使用时长检查
**调用时机**：
1. 进入社区页面
2. 退出社区页面
3. App进入后台/前台
4. 实时计时检查

### YCHealthKitVip2ABTest
**功能**：VIP2.0 AB测试检查
**调用时机**：
1. 初始化且有网络
2. 登录成功

## 关键实现要点

### 1. 必需的属性

```swift
var isHealth: Bool = false           // 健康状态
var headthInfo: String = ""          // 健康信息描述
var currentDealEvent: HealthEventKeys = .InitApp  // 当前事件
var isRequesting: Bool = false       // 是否正在请求
var isForceFetch: Bool = false       // 是否强制拉取
```

### 2. 必需的方法

```swift
// 返回健康状态
public override func healthState() -> (String, Bool, String)

// 接收生命周期事件
public override func onReceive(eventKey: HealthEventKeys, _ callback: ((String, Any) -> ())?)

// 定时器触发（如需要）
public override func onTimerAction()
```

### 3. 网络检查逻辑

```swift
// 检查网络状态
if YCHealthKitManager.shared.netState == "none" {
    if isForceFetch {
        self.startForceFetch()  // 无网络时，标记需要强制拉取
        return
    } else {
        callback?(self.name, ["status": "failed"])
        return
    }
}
```

### 4. 防重复请求

```swift
if isRequesting == false {
    isRequesting = true
} else {
    // 正在请求，忽略本次
    if isForceFetch == true {
        self.startForceFetch()
    }
    return
}
```

### 5. 定时器设置

```swift
// 设置定时检查（单位：分钟）
self.setTimerEvent(minuteIntervel: 10)

// 关闭定时器
self.setTimerEvent(minuteIntervel: 0)
```

## 端点注册

创建端点后，需要在 YCHealthKitManager 中注册：

```swift
// 在 YCHealthKitManager 初始化时注册
YCHealthKitManager.shared.registerEndpoint(YC端点名(name: "端点名称"))
```

## 使用端点

### 触发事件

```swift
// 在需要的地方触发事件
YCHealthKitManager.shared.spreadEvent(
    eventKey: .UserSettingUpdate,
    nil
)

// 带回调的触发
YCHealthKitManager.shared.spreadEvent(
    eventKey: .LoginOrRegisterSuccess,
    nil
) { name, result in
    print("端点 \(name) 完成，结果：\(result)")
}
```

### 查询健康状态

```swift
// 获取所有端点的健康状态
let states = YCHealthKitManager.shared.getAllHealthStates()
for state in states {
    let (name, isHealth, info) = state
    print("端点：\(name), 健康：\(isHealth), 说明：\(info)")
}
```

## 命名规范

### 端点类命名

- **信息更新类**：`YCHealthKitUserInfo`、`YCHealthKitVipInfo`
- **配置检查类**：`YCHealthKitSwitch`、`YCHealthKitConfig`
- **服务检查类**：`YCHealthKitPayment`、`YCHealthKitVideo`
- **功能检查类**：`YCHealthKitCommunityCheck`、`YCHealthKitFeatureCheck`
- **数据同步类**：`YCHealthKitSalt`、`YCHealthKitCache`

### 文件命名

- 文件名：`YCHealthKit[功能名].swift`
- 类名：`YCHealthKit[功能名]`

## 注意事项

1. **中文注释**：添加端点功能描述和调用时机说明
2. **内存管理**：使用 `[weak self]` 避免循环引用
3. **网络检查**：始终检查网络状态再进行请求
4. **防重复请求**：使用 `isRequesting` 标记防止重复
5. **强制拉取**：无网络时支持强制拉取，网络恢复后自动执行
6. **定时器管理**：不需要时记得关闭定时器
7. **回调处理**：成功和失败都要执行回调
8. **健康状态**：及时更新 `isHealth` 和 `headthInfo`

## 调试建议

### 1. 测试不同生命周期事件

```swift
// 测试初始化事件
YCHealthKitManager.shared.spreadEvent(eventKey: .InitAndHaveInternet, nil)

// 测试登录事件
YCHealthKitManager.shared.spreadEvent(eventKey: .LoginOrRegisterSuccess, nil)

// 测试网络重连
YCHealthKitManager.shared.spreadEvent(eventKey: .NetworkReconnect, nil)
```

### 2. 查看健康状态

```swift
let (name, isHealth, info) = endpoint.healthState()
print("端点：\(name)")
print("健康：\(isHealth)")
print("信息：\(info)")
```

### 3. 模拟无网络场景

```swift
// 在测试时可以模拟无网络
YCHealthKitManager.shared.netState = "none"
// 触发事件，验证强制拉取逻辑
```

## 完整示例

**用户请求**："创建一个支付服务健康检查端点"

**创建文件**：`YCMath-iOS/Utils/YCHealthKit/YCHealthKitPayment.swift`

**生成代码**：
```swift
import Foundation
import YCPlatformManagers
import YCPlatformIAPManager

///  ---------------------------------------------------------------
///  支付服务健康检查端点
///  调用时机：1.登录成功 2.支付成功 3.进入我的页面
///  -------------------------------------------------------------------------------------------

@objc(YCHealthKitPayment)
@objcMembers public class YCHealthKitPayment: YCHealthKitBaseCronTab {
    
    var isHealth: Bool = false
    var headthInfo: String = ""
    var currentDealEvent: HealthEventKeys = .InitApp
    var isRequesting: Bool = false
    var isForceFetch: Bool = false
    
    override init(name: String) {
        super.init(name: name)
    }
    
    public override func healthState() -> (String, Bool, String) {
        return (name, isHealth, headthInfo)
    }
    
    public override func onReceive(eventKey: HealthEventKeys, _ callback: ((String, Any) -> ())?) {
        switch eventKey {
        case .LoginOrRegisterSuccess:
            self.checkPaymentHealth(eventKey, isForceFetch: true, callback: callback)
        case .PayClassSuccess:
            self.checkPaymentHealth(eventKey, isForceFetch: true, callback: callback)
        case .EnterMyTab:
            self.checkPaymentHealth(eventKey, isForceFetch: false, callback: nil)
        default:
            break
        }
    }
    
    func checkPaymentHealth(_ eventKey: HealthEventKeys, isForceFetch: Bool, callback: ((String, Any) -> ())?) {
        self.currentDealEvent = eventKey
        
        if YCHealthKitManager.shared.netState == "none" {
            if isForceFetch {
                self.startForceFetch()
            }
            return
        }
        
        if isRequesting {
            if isForceFetch {
                self.startForceFetch()
            }
            return
        }
        
        isRequesting = true
        
        // 检查支付服务状态
        YCIAPManager.shared().checkServiceStatus { [weak self] success in
            guard let self = self else { return }
            self.isRequesting = false
            if success {
                self.isHealth = true
                self.headthInfo = ""
                callback?(self.name, ["status": "success"])
                self.stopForceFetch()
            } else {
                self.isHealth = false
                self.headthInfo = "生命周期：\(eventKey.rawValue), 支付服务不可用"
                callback?(self.name, ["status": "failed"])
            }
        }
    }
    
    func startForceFetch() {
        self.isForceFetch = true
        self.setTimerEvent(minuteIntervel: 1)
    }
    
    func stopForceFetch() {
        self.isForceFetch = false
        self.setTimerEvent(minuteIntervel: 0)
    }
}
```

## 创建流程

1. 调用 MCP 获取项目规范
2. 确认端点信息（名称、监控服务、触发时机）
3. 选择端点类型（定时检查型/事件驱动型/计时器型）
4. 创建端点类文件
5. 实现必需方法（healthState、onReceive、onTimerAction）
6. 实现健康检查逻辑
7. 验证代码可编译
8. 提示如何注册和使用端点
