## 项目代码开发规则（YCMath-iOS）

> **给 Agent**：本文很长。**禁止默认通读**。仅在 common/swift/objc/样板间不够用时，按目录跳到对应「###」节。  
> 日常开发请优先：`ycmath-ios-dev-assistant/references/samples/` 骨架 + `rules/common|swift|objc`。

> 目的：统一技术栈与最小用法，降低心智负担与维护成本。仅给出最小示例，不改动现有业务逻辑；注释为中文且只保留关键说明。

### 1. 总则
- **语言**：Swift 为主，保留 OC 存量, Swift 使用 5.0 语法
- **模块化**：优先使用中台封装库（YCPlatform 系列）
- **引入顺序**：能用平台库不直连第三方；能用已有工具不重复造轮子
- **最低版本**：iOS 11.0
- **注释**：
全部中文注释、精炼到一两行
仅新增注释，不改任何已有代码与注释
不加入日志、不改变标点与缩进

### 2. UI 与布局
- **使用库**：Swift用SwitchUI（Swift 声明式 UI）
- **适用场景**：新增 Swift 页面优先使用 SwitchUI库；OC 页面用 Frame或YogaKit；
- **要求**：UI 如果要求做横竖屏适配，页面的 UI 遵循断电适配原则，使用屏幕断点检测规则进行布局
- **用法**

### 3. 屏幕适配库
- **使用库**：屏幕适配库包含所有屏幕的宽高尺寸定义，横竖屏适配工具类等
- **适用场景**： 需要屏幕适配的也页面；
- **要求**：能用屏幕适配的能力一定要优先使用, 页面如果要横竖屏适配一定要考虑顶部和底部安全区域值的变化
- **用法**

```objc
// 导入屏幕库
#import YCPlatformScreen

// 屏幕断点检测工具类
YCUIBreakPointTools

// 屏幕断点区分
@objc public enum YCBreakPointType: Int {
    case fold = 0  // 手机横屏
    case sm        // 手机竖屏
    case pad_sm    // pad-竖屏-小
    case pad_md    // pad-竖屏-中
    case pad_lg    // pad-横屏-大
}

// 获取当前的屏幕断点
YCUIBreakPointTools.shared.currType

// 获取当前的屏幕方向
YCUIBreakPointTools.shared.currOrientation

// 监听系统屏幕断点变化
YCUIBreakPointTools.shared.addBreakPointChangeObserve(identifer: "key") { type in
    print("当前断点类型变化：\(type)")
    if type == .fold {
        print("当前为折叠屏横屏模式")
    } else if type == .sm {
        print("当前为手机竖屏模式")
    } else if type == .pad_sm {
        print("当前为pad竖屏小模式")
    } else if type == .pad_md {
        print("当前为pad竖屏中模式")
    } else if type == .pad_lg {
        print("当前为pad横屏大模式")
    }
}

// 监听系统屏幕方向变化
YCUIBreakPointTools.shared.addOrientationChangeObserve(identifer: "key") { type in
    if type == .landscape {
        print("横屏")
    } else {
        print("竖屏")
    }
}

/// 断点数值快捷转换函数
public func BPoint(type: YCBreakPointType, fold: CGFloat, sm: CGFloat, pad_sm: CGFloat, pad_md: CGFloat, pad_lg: CGFloat) -> CGFloat {
    switch type {
        case .fold:
            return fold
        case .sm:
            return sm
        case .pad_sm:
            return pad_sm
        case .pad_md:
            return pad_md
        case .pad_lg:
            return pad_lg
    }
}

// ==================Swift全局尺寸宏定义==================
/// 屏幕的宽度，因为是`let`，不会随着横竖屏改变，大多数情况下，是可以直接使用此常量
public let kScreenWidth = UIScreen.main.bounds.size.width
/// 屏幕的高度，因为是`let`，不会随着横竖屏改变，大多数情况下，是可以直接使用此常量
public let kScreenHeight = UIScreen.main.bounds.size.height

/// 屏幕的宽度，⚠️计算属性，会随着横竖屏改变，比如需要横竖屏适配、纯横屏页面等情况，建议使用此属性
/// - Note: https://blog.csdn.net/a787188834/article/details/90033627
public var ycScreenWidth: CGFloat { UIScreen.main.bounds.size.width }
/// 屏幕的高度，⚠️计算属性，会随着横竖屏改变，比如需要横竖屏适配、纯横屏页面等情况，建议使用此属性
/// - Note: https://blog.csdn.net/a787188834/article/details/90033627
public var ycScreenHeight: CGFloat { UIScreen.main.bounds.size.height }

/// 屏幕恒定的宽高(竖屏下的)
public var PortraitScreenWidth: CGFloat { YCDeviceOrientation.shared().deviceWidth }
public var PortraitScreenHeight: CGFloat { YCDeviceOrientation.shared().deviceHeight }
public var PortraitStatusBarHeight: CGFloat { YCDeviceOrientation.shared().statusBarHeight }
public var PortraitNavigationBarHeight: CGFloat { YCDeviceOrientation.shared().navigationBarHeight }

// 屏幕恒定的宽高(竖屏下的)
public var LandscapeScreenWidth: CGFloat { YCDeviceOrientation.shared().deviceHeight }
public var LandscapeScreenHeight: CGFloat { YCDeviceOrientation.shared().deviceWidth }

/** 宽缩放比例 */
public var ScaleW: Double { PortraitScreenWidth/375.0 }
/** 高缩放比例 */
public var ScaleH: Double { PortraitScreenHeight/667.0 }

/** Pad宽缩放比例 */
public var ScalePW: Double { PortraitScreenWidth/768.0 }
/** Pad高缩放比例 */
public var ScalePH: Double { PortraitScreenHeight/1024.0 }

public let iPad = (UIDevice().userInterfaceIdiom == UIUserInterfaceIdiom.pad)

public let iPhone4:Bool = __CGSizeEqualToSize(CGSize(width: 320, height: 480), UIScreen.main.bounds.size);

public let iPhone5:Bool = __CGSizeEqualToSize(CGSize(width: 320, height: 568), UIScreen.main.bounds.size);

/// IOS11
public func iOS11() -> Bool
{
    if #available(iOS 11.0, *) {
        return true
    } else {
        return false
    }
}
public let IOS11 = iOS11()

/// 底部的安全距离
public func bottomSafeAreaHeight() -> CGFloat {
    if #available(iOS 11.0, *) {
        return UIApplication.shared.windows.first?.safeAreaInsets.bottom ?? 0.0
    } else {
        return 0.0
    }
}
public let BottomSafeAreaHeight = bottomSafeAreaHeight()

/// 顶部的安全距离
public func topSafeAreaHeight() -> CGFloat {
    if #available(iOS 11.0, *) {
        return UIApplication.shared.windows.first?.safeAreaInsets.top ?? 0.0
    } else {
        return 0.0
    }
}

/// 顶部安全距离(刘海高度)
public let TopSafeAreaHeight = topSafeAreaHeight() > 0 ? topSafeAreaHeight() : 0.0

/// 左的安全距离
public func leftSafeAreaHeight() -> CGFloat {
    if #available(iOS 11.0, *) {
        return UIApplication.shared.windows.first?.safeAreaInsets.left ?? 0.0
    } else {
        return 0.0
    }
}

/// 右的安全距离
public func rightSafeAreaHeight() -> CGFloat {
    if #available(iOS 11.0, *) {
        return UIApplication.shared.windows.first?.safeAreaInsets.right ?? 0.0
    } else {
        return 0.0
    }
}

/// 导航栏默认y
public let STATUS_BAR_HEIGHT = UIApplication.shared.statusBarFrame.size.height

/// 导航栏高度
public let NavigationHeight = STATUS_BAR_HEIGHT + 44

/// tabbar 高度
public let TabBarHeight = (BottomSafeAreaHeight + 49)

// ==================Object-C全局尺寸宏定义==================

#define iPad [[UIDevice currentDevice] userInterfaceIdiom] == UIUserInterfaceIdiomPad

#define iPhone4 ([UIScreen instancesRespondToSelector:@selector(currentMode)] ? CGSizeEqualToSize(CGSizeMake(640, 960),  [[UIScreen mainScreen] currentMode].size) || CGSizeEqualToSize(CGSizeMake(320, 480), [[UIScreen mainScreen] currentMode].size) : NO)

#define iPhone5 ([UIScreen instancesRespondToSelector:@selector(currentMode)] ? CGSizeEqualToSize(CGSizeMake(640, 1136), [[UIScreen mainScreen] currentMode].size) : NO)

#define iPhone6 ([UIScreen instancesRespondToSelector:@selector(currentMode)] ? (CGSizeEqualToSize(CGSizeMake(750, 1334), [[UIScreen mainScreen] currentMode].size) || CGSizeEqualToSize(CGSizeMake(640, 1136), [[UIScreen mainScreen] currentMode].size)) : NO)

#define iPhone6plus ([UIScreen instancesRespondToSelector:@selector(currentMode)] ? (CGSizeEqualToSize(CGSizeMake(1125, 2001), [[UIScreen mainScreen] currentMode].size) || CGSizeEqualToSize(CGSizeMake(1242, 2208), [[UIScreen mainScreen] currentMode].size)) : NO)

#define iPhoneX (IOS11 ? (HOME_INDICATOR_HEIGHT > 0) || (STATUS_BAR_HEIGHT > 20) : NO)

#define iPhone6W 750.f/2 

#define IPAD_WIDTH 1.368 * iPhone6W

/** 宽缩放比例 */
#define ScaleW  (PortraitScreenWidth/375.f)
/** 高缩放比例 */
#define ScaleH  (PortraitScreenHeight/667.f)

/** Pad宽缩放比例 */
#define ScalePW  (PortraitScreenWidth/768.f)
/** Pad高缩放比例 */
#define ScalePH  (PortraitScreenHeight/1024.f)

// 宽
#define W(ipadw, iphonew) iPad ? (ScalePW * (ipadw)) : (ScaleW * (iphonew))
// 高
#define H(ipadw, ipadh, iphonew, iphoneh) W(ipadw,iphonew) / ((iPad ? ipadw : iphonew) / (iPad ? ipadh : iphoneh))
// 字体高
#define FSCALE(fontSize, ipadw, ipadh, iphonew, iphoneh) fontSize * H(ipadw,ipadh,iphonew,iphoneh) / (iPad ? ipadh : iphoneh)

// 距离屏幕左边的间距
#define MARGIN_LEFT (iPad ? 24.f : 16.f)
// 距离屏幕右边的间距
#define MARGIN_RIGHT (iPad ? 24.f : 16.f)

// 距离屏幕左边的间距,UI新规定
#define MARGIN_LEFT_NEW (iPad ? 30.f : 20.f)
// 距离屏幕右边的间距，UI新规定
#define MARGIN_RIGHT_NEW (iPad ? 30.f : 20.f)

#pragma mark - Frame

// 屏幕恒定的宽高(竖屏下的)
#define  PortraitScreenWidth  ([YCDeviceOrientation shared].deviceWidth)
#define  PortraitScreenHeight  ([YCDeviceOrientation shared].deviceHeight)
#define  PortraitStatusBarHeight  ([YCDeviceOrientation shared].statusBarHeight)
#define  PortraitNavigationBarHeight  ([YCDeviceOrientation shared].navigationBarHeight)
#define  PortraitSafeAreaTopHeight  ([YCDeviceOrientation shared].safeTopHeight)

// 屏幕恒定的宽高(竖屏下的)
#define  LandscapeScreenWidth  ([YCDeviceOrientation shared].deviceHeight)
#define  LandscapeScreenHeight  ([YCDeviceOrientation shared].deviceWidth)

#define BackHeight      (IOS7==YES ? 0

// 导航栏默认y
#define STATUS_BAR_HEIGHT [UIApplication sharedApplication].statusBarFrame.size.height

// tabBar高度
#warning 已废弃，请移步动态获取当前 tabbar 高度
#define TAB_BAR_HEIGHT (iPhoneX ? (49.f + 34.f) : 49.f)

// home indicator
#define HOME_INDICATOR_HEIGHT (IOS11 ? [UIApplication sharedApplication].keyWindow.safeAreaInsets.bottom : 0)

// SafaArea Left
#define SAFEAREA_LEFT (IOS11 ? [UIApplication sharedApplication].keyWindow.safeAreaInsets.left : 0)
// SafaArea Right
#define SAFEAREA_Right (IOS11 ? [UIApplication sharedApplication].keyWindow.safeAreaInsets.right : 0)
// SafaArea Left
#define SAFEAREA_Top (IOS11 ? [UIApplication sharedApplication].keyWindow.safeAreaInsets.top : 0)
// SafaArea Left
#define SAFEAREA_Bottom (IOS11 ? [UIApplication sharedApplication].keyWindow.safeAreaInsets.bottom : 0)

// 如果是iphoneX 底部黑条区域的高度，这个区域苹果不建议放任何元素
#define IPHONE_FOOTER_HEIGHT HOME_INDICATOR_HEIGHT

```

### 4. 工具库
- **使用库**：Swift用SwitchUI（Swift 声明式 UI）
- **适用场景**：新增 Swift 页面优先使用 SwitchUI库；OC 页面用 Frame或YogaKit；
- **要求**：UI 如果要求做横竖屏适配，页面的 UI 遵循断电适配原则，使用屏幕断点检测规则进行布局
- **用法**

```objc
YCPlatformTools 工具类总结
========================================

一、音频相关 (Audio)
----------------------------------------

1. YCAudioPlayTool - 音频播放工具
#import "YCAudioPlayTool.h"

// 播放音频文件
[[YCAudioPlayTool sharedInstance] playAudioWithPath:@"audio.mp3"];

// 停止播放
[[YCAudioPlayTool sharedInstance] stopPlay];


2. YCResourceDownloader - 资源下载工具
#import "YCResourceDownloader.h"

// 下载资源
[[YCResourceDownloader sharedInstance] downloadResourceWithURL:@"http://example.com/resource.mp3" 
                                                    completion:^(NSString *localPath, NSError *error) {
    if (!error) {
        NSLog(@"下载成功：%@", localPath);
    }
}];


3. UIView+YCBGMTools - 背景音乐工具扩展
#import "UIView+YCBGMTools.h"

// 设置背景音乐
[self.view yc_setBackgroundMusic:@"bgm.mp3"];


二、计算相关 (Calculate)
----------------------------------------

1. YCFloatOperation - 浮点数精确计算工具
#import "YCFloatOperation.h"

// 浮点数比较（避免精度问题）
BOOL isEqual = [YCFloatOperation compareFloat:0.1f withFloat:0.2f] == NSOrderedAscending;

// 浮点数相加
CGFloat result = [YCFloatOperation addFloat:0.1f withFloat:0.2f];

// 浮点数相减
CGFloat result = [YCFloatOperation subtractFloat:0.3f withFloat:0.1f];

// 浮点数相乘
CGFloat result = [YCFloatOperation multiplyFloat:0.1f withFloat:0.2f];

// 浮点数相除
CGFloat result = [YCFloatOperation divideFloat:0.3f withFloat:0.1f];


2. YCRealTime - 系统真实时间工具
#import "YCRealTime.h"

// 获取系统真实时间戳
NSTimeInterval timestamp = [[YCRealTime sharedInstance] currentTimestamp];

// 获取系统真实时间（NSDate）
NSDate *realDate = [[YCRealTime sharedInstance] currentDate];


三、日历相关 (Calendar)
----------------------------------------

1. YCEventCalendarTool - 事件日历工具
#import "YCEventCalendarTool.h"

// 添加事件到系统日历
YCEventCalendarModel *event = [[YCEventCalendarModel alloc] init];
event.title = @"会议";
event.startDate = [NSDate date];
event.endDate = [[NSDate date] dateByAddingTimeInterval:3600];
event.notes = @"重要会议";

[[YCEventCalendarTool sharedInstance] addEvent:event 
                                      completion:^(BOOL success, NSError *error) {
    if (success) {
        NSLog(@"事件添加成功");
    }
}];

// 查询事件
[[YCEventCalendarTool sharedInstance] queryEventsWithStartDate:startDate 
                                                       endDate:endDate 
                                                    completion:^(NSArray<YCEventCalendarModel *> *events) {
    NSLog(@"查询到 %lu 个事件", (unsigned long)events.count);
}];


四、加密相关 (Cryptography)
----------------------------------------

1. YCFileHash - 文件哈希值计算
#import "YCFileHash.h"

// 计算文件的 MD5
NSString *md5 = [YCFileHash md5HashOfFileAtPath:@"/path/to/file"];

// 计算文件的 SHA1
NSString *sha1 = [YCFileHash sha1HashOfFileAtPath:@"/path/to/file"];

// 计算文件的 SHA512
NSString *sha512 = [YCFileHash sha512HashOfFileAtPath:@"/path/to/file"];

// 计算数据的 MD5
NSData *data = [@"test" dataUsingEncoding:NSUTF8StringEncoding];
NSString *md5 = [YCFileHash md5HashOfData:data];


2. RSA - RSA 非对称加密工具
#import "RSA.h"

// 使用公钥加密
NSString *encrypted = [RSA encryptString:@"plaintext" publicKey:@"public_key_string"];

// 使用私钥解密
NSString *decrypted = [RSA decryptString:encrypted privateKey:@"private_key_string"];


五、日志相关 (Log)
----------------------------------------

1. YCSLog - 日志工具
#import "YCSLog.h"

// 打印日志
YCSLog(@"这是一条日志信息");

// 打印带标签的日志
YCSLogTag(@"TAG", @"这是一条带标签的日志");


六、网络诊断相关 (Ping)
----------------------------------------

1. YCPingManager - Ping 管理器 (Swift)
import YCPlatformTools

let pingManager = YCPingManager()
pingManager.ping(host: "www.baidu.com") { result in
    switch result {
    case .success(let time):
        print("Ping 成功，延迟：\(time)ms")
    case .failure(let error):
        print("Ping 失败：\(error)")
    }
}


2. YCSimplePing - 简单 Ping 工具
#import "YCSimplePing.h"

YCSimplePing *pinger = [[YCSimplePing alloc] initWithHostName:@"www.baidu.com"];
pinger.delegate = self;
[pinger start];


3. YCGetRemoteDnsInfo - 远程 DNS 信息获取
#import "YCGetRemoteDnsInfo.h"

[[YCGetRemoteDnsInfo sharedInstance] getDnsInfoWithHost:@"www.baidu.com" 
                                               completion:^(NSDictionary *dnsInfo) {
    NSLog(@"DNS 信息：%@", dnsInfo);
}];


七、序列化相关 (Serialization)
----------------------------------------

1. YCBase64Tool - Base64 编码解码工具
#import "YCBase64Tool.h"

// Base64 编码
NSString *encoded = [YCBase64Tool base64EncodeString:@"hello world"];

// Base64 解码
NSString *decoded = [YCBase64Tool base64DecodeString:encoded];

// Base64 编码数据
NSData *data = [@"test" dataUsingEncoding:NSUTF8StringEncoding];
NSString *encodedData = [YCBase64Tool base64EncodeData:data];


八、验证相关 (Verify)
----------------------------------------

1. RegularVerifyUtil - 正则验证工具
#import "RegularVerifyUtil.h"

// 验证邮箱
BOOL isValidEmail = [RegularVerifyUtil validateEmail:@"test@example.com"];

// 验证手机号
BOOL isValidMobile = [RegularVerifyUtil validateMobile:@"13800138000"];

// 验证身份证号
BOOL isValidID = [RegularVerifyUtil validateIdentityCard:@"110101199001011234"];

// 验证银行卡号
BOOL isValidBankCard = [RegularVerifyUtil validateBankCardNumber:@"6222021234567890"];

// 验证密码
BOOL isValidPassword = [RegularVerifyUtil validatePassword:@"password123"];

// 验证昵称
BOOL isValidNickname = [RegularVerifyUtil validateNickname:@"用户名"];

// 验证验证码
BOOL isValidVerifyCode = [RegularVerifyUtil validateVerifyCode:@"123456"];

// 验证日期
BOOL isValidDate = [RegularVerifyUtil validateDate:@"2024-01-01"];


九、压缩相关 (ZIP)
----------------------------------------

1. GZIP - GZIP 压缩工具
#import "GZIP.h"

// 压缩数据
NSData *originalData = [@"test data" dataUsingEncoding:NSUTF8StringEncoding];
NSData *compressedData = [originalData gzippedData];

// 解压数据
NSData *decompressedData = [compressedData gunzippedData];

// 判断是否是 GZIP 格式
BOOL isGzipped = [compressedData isGzippedData];


十、运行时相关 (Runtime)
----------------------------------------

1. YCRuntimeTool - 运行时工具
#import "YCRuntimeTool.h"

// 获取类的所有属性
NSArray *properties = [YCRuntimeTool getAllPropertiesOfClass:[MyClass class]];

// 获取类的所有方法
NSArray *methods = [YCRuntimeTool getAllMethodsOfClass:[MyClass class]];

// 动态调用方法
id result = [YCRuntimeTool performSelector:@selector(methodName) 
                                  onTarget:target 
                                withObject:parameter];


2. NullSafe - 空指针保护
// 自动启用，无需手动调用
// 防止数组、字典等容器访问空值导致的崩溃


十一、调试相关 (Debug)
----------------------------------------

1. YCTimeCounterTool - 时间计数器工具
#import "YCTimeCounterTool.h"

// 添加计数点
[[YCTimeCounterTool shared] addCounterPointByKey:@"APPLaunch" name:@"应用启动"];

// 添加计数点并记录时间
[[YCTimeCounterTool shared] addCounterPointByKey:@"PageLoad" name:@"页面加载"];

// 获取两个计数点之间的时间差
NSTimeInterval timeInterval = [[YCTimeCounterTool shared] timeIntervalBetweenKey:@"APPLaunch" 
                                                                           andKey:@"PageLoad"];

// 打印所有计数点
[[YCTimeCounterTool shared] printAllCounterPoints];


2. YCDebugGetCPUTool - CPU 获取工具
#import "YCDebugGetCPUTool.h"

// 获取当前 CPU 使用率
CGFloat cpuUsage = [[YCDebugGetCPUTool sharedInstance] getCpuUsage];

// 获取当前线程的 CPU 使用率
CGFloat threadCpuUsage = [[YCDebugGetCPUTool sharedInstance] getCurrentThreadCpuUsage];


3. YCGPUUtilization - GPU 使用率工具
#import "YCGPUUtilization.h"

// 获取 GPU 使用率
CGFloat gpuUsage = [[YCGPUUtilization sharedInstance] getGPUUsage];


4. YCDebugFpsInfo - FPS 信息工具
#import "YCDebugFpsInfo.h"

// 开始监控 FPS
[[YCDebugFpsInfo sharedInstance] startMonitoring];

// 停止监控 FPS
[[YCDebugFpsInfo sharedInstance] stopMonitoring];

// 设置代理
[YCDebugFpsInfo sharedInstance].delegate = self;

// 实现代理方法
- (void)fpsInfo:(YCDebugFpsInfo *)fpsInfo didUpdateFps:(CGFloat)fps {
    NSLog(@"当前 FPS：%.2f", fps);
}


5. YCBacktraceLogger - 堆栈日志工具
#import "YCBacktraceLogger.h"

// 获取当前线程的堆栈信息
NSString *backtrace = [YCBacktraceLogger backtraceOfCurrentThread];

// 获取指定线程的堆栈信息
NSString *backtrace = [YCBacktraceLogger backtraceOfThread:thread];


6. YCEnvironmentalConfig - 环境配置工具
#import "YCEnvironmentalConfig.h"

// 判断是否是 App Store 版本
BOOL isAppStore = [YCEnvironmentalConfig isAppleStore];

// 判断是否是测试环境
BOOL isTest = [YCEnvironmentalConfig isTestEnvironment];


7. YCDDLogLevelSetting - DDLog 日志级别设置
#import "YCDDLogLevelSetting.h"

// 设置日志级别
[[YCDDLogLevelSetting sharedInstance] setLogLevel:DDLogLevelDebug];


十二、设备信息相关 (Device)
----------------------------------------

1. YCGetDeviceInfoTool - 设备信息获取工具
#import "YCGetDeviceInfoTool.h"

// 获取设备型号
NSString *deviceModel = [YCGetDeviceInfoTool getDeviceModel];

// 获取设备名称
NSString *deviceName = [YCGetDeviceInfoTool getDeviceName];

// 获取系统版本
NSString *systemVersion = [YCGetDeviceInfoTool getSystemVersion];

// 获取设备唯一标识
NSString *deviceID = [YCGetDeviceInfoTool getDeviceID];

// 获取所有设备信息
NSDictionary *deviceInfo = [YCGetDeviceInfoTool getAllDeviceInfo];


2. YCGetLocalDnsInfo - 本地 DNS 信息获取
#import "YCGetLocalDnsInfo.h"

// 获取本地 DNS 信息
NSDictionary *dnsInfo = [[YCGetLocalDnsInfo sharedInstance] getLocalDnsInfo];
NSLog(@"DNS 服务器：%@", dnsInfo[@"dnsServers"]);


3. YCGetOperatorsInfo - 运营商信息获取
#import "YCGetOperatorsInfo.h"

// 获取运营商信息
NSDictionary *operatorsInfo = [[YCGetOperatorsInfo sharedInstance] getOperatorsInfo];
NSString *carrierName = operatorsInfo[@"carrierName"];
NSString *mobileCountryCode = operatorsInfo[@"mobileCountryCode"];


4. FCUUID - UUID 生成工具
#import "FCUUID.h"

// 获取设备 UUID
NSString *uuid = [[FCUUID sharedInstance] uuid];

// 获取应用 UUID
NSString *appUUID = [[FCUUID sharedInstance] uuidForSession];

// 获取设备 UUID（持久化）
NSString *deviceUUID = [[FCUUID sharedInstance] uuidForDevice];


5. OpenUDID - OpenUDID 生成工具
#import "OpenUDID.h"

// 生成 OpenUDID
NSString *openUDID = [OpenUDID value];
NSLog(@"生成的 OpenUDID：%@", openUDID);


十三、存储相关 (Storage)
----------------------------------------

1. YCUserPrefrencesSetting - 用户偏好设置（UserDefaults 封装）
#import "YCUserPrefrencesSetting.h"

// 保存值
[YCUserPrefrencesSetting saveWithKey:@"username" value:@"testuser"];

// 获取值
NSString *username = [YCUserPrefrencesSetting valueWithKey:@"username"];

// 删除指定 key
[YCUserPrefrencesSetting removeValueForKey:@"username"];

// 清除所有数据
[YCUserPrefrencesSetting cleanAll];

// 使用 RAC 监听值变化
[[YCUserPrefrencesSetting rac_valueWithKey:@"username"] subscribeNext:^(id x) {
    NSLog(@"username 值变化为：%@", x);
}];


2. YCKeychainUDID - Keychain UDID 工具
#import "YCKeychainUDID.h"

// 保存 UDID 到 Keychain
[YCKeychainUDID saveUDID:@"unique_device_id"];

// 从 Keychain 读取 UDID
NSString *udid = [YCKeychainUDID getUDID];

// 删除 Keychain 中的 UDID
[YCKeychainUDID deleteUDID];


3. SJSQLite3 - SQLite3 数据库工具
#import "SJSQLite3.h"

// 创建数据库
SJSQLite3 *db = [[SJSQLite3 alloc] initWithDatabasePath:@"/path/to/database.db"];

// 创建表
[db createTable:[MyModel class] error:NULL];

// 插入数据
MyModel *model = [[MyModel alloc] init];
[db insert:model error:NULL];

// 查询数据
NSArray<MyModel *> *results = [db objectsForClass:[MyModel class] 
                                         conditions:@[@"id = 1"] 
                                              error:NULL];

// 更新数据
[db update:model error:NULL];

// 删除数据
[db delete:model error:NULL];


十四、RAC 相关扩展 (RAC)
----------------------------------------

1. RACDebounce - RAC 防抖工具
#import "RACDebounce.h"

// 创建防抖信号
RACSignal *debouncedSignal = [[textField.rac_textSignal debounce:0.3] 
                               subscribeNext:^(NSString *text) {
    NSLog(@"防抖后的文本：%@", text);
}];


2. RACSignal+YCOperations - RAC 信号操作扩展
#import "RACSignal+YCOperations.h"

// 使用扩展方法
RACSignal *signal = [RACSignal createSignal:^RACDisposable *(id<RACSubscriber> subscriber) {
    [subscriber sendNext:@1];
    return nil;
}];


3. RACQueueScheduler+YCTimer - RAC 定时器扩展
#import "RACQueueScheduler+YCTimer.h"

// 创建定时器
RACQueueScheduler *scheduler = [RACQueueScheduler scheduler];
RACDisposable *disposable = [scheduler yc_scheduleAfter:1.0 
                                                interval:1.0 
                                                  action:^{
    NSLog(@"定时器触发");
}];


十五、组件化相关 (Componentable)
----------------------------------------

1. YCComponentable - OC-Redux 模式框架
#import "YCComponentable.h"

// 创建组件
id<YCComponentable> component = [YCComponentBuilder buildComponentWithClass:[MyComponent class]];

// 设置属性
[component setProps:@{@"title": @"标题"}];

// 获取状态
id state = [component getState];

// 分发动作
[component dispatchAction:[YCStoreAction actionWithType:@"UPDATE_TITLE" payload:@{@"title": @"新标题"}]];


十六、常用分类扩展 (Categories)
----------------------------------------

NSString 分类
// NSString+AES - AES 加密
NSString *encrypted = [@"plaintext" yc_aesEncryptWithKey:@"key"];

// NSString+URLEncoding - URL 编码
NSString *encoded = [@"test string" yc_urlEncode];

// NSString+YCPrivacyHandle - 隐私处理
NSString *maskedPhone = [@"13800138000" yc_maskPhoneNumber];

// NSString+YCQueryConfig - URL 参数添加
NSString *url = [@"http://example.com" yc_addQueryParams:@{@"key": @"value"}];


UIImage 分类
// UIImage+TintColor - 图片染色
UIImage *tintedImage = [[UIImage imageNamed:@"icon"] yc_tintColor:[UIColor redColor]];

// UIImage+Util - 图片工具
UIImage *resizedImage = [[UIImage imageNamed:@"image"] yc_resizeToSize:CGSizeMake(100, 100)];


UIView 分类
// UIView+YCFrame - Frame 快捷操作
self.view.yc_left = 10;
self.view.yc_top = 20;
self.view.yc_width = 100;
self.view.yc_height = 200;


UIButton 分类
// UIButton+YCControl - 防止重复点击
self.button.yc_preventDuplicateClick = YES;
self.button.yc_clickInterval = 1.0; // 1秒内只能点击一次


使用示例总结
========================================

完整示例：用户登录验证
#import "YCPlatformTools.h"

// 1. 验证手机号格式
if (![RegularVerifyUtil validateMobile:phoneNumber]) {
    NSLog(@"手机号格式不正确");
    return;
}

// 2. 保存用户偏好
[YCUserPrefrencesSetting saveWithKey:@"lastLoginPhone" value:phoneNumber];

// 3. 记录登录时间点
[[YCTimeCounterTool shared] addCounterPointByKey:@"UserLogin" name:@"用户登录"];

// 4. 获取设备信息用于上报
NSDictionary *deviceInfo = [YCGetDeviceInfoTool getAllDeviceInfo];
NSLog(@"设备信息：%@", deviceInfo);


完整示例：文件下载和验证
#import "YCPlatformTools.h"

// 1. 下载文件
[[YCResourceDownloader sharedInstance] downloadResourceWithURL:fileURL 
                                                    completion:^(NSString *localPath, NSError *error) {
    if (error) {
        NSLog(@"下载失败：%@", error);
        return;
    }
    
    // 2. 验证文件 MD5
    NSString *fileMD5 = [YCFileHash md5HashOfFileAtPath:localPath];
    if ([fileMD5 isEqualToString:expectedMD5]) {
        NSLog(@"文件验证通过");
    } else {
        NSLog(@"文件验证失败");
    }
}];

应用全局字体宏定义

/** DINCond-Black 字体 */
static NSString * const DINCond_Black_Font = @"AlibabaPuHuiTi_2_105_Heavy";

/** 苹方细字体 */
static NSString * const SYSTEM_Light_FONT = @"PingFangSC-Light";
/** 苹方常规字体 */
static NSString * const SYSTEM_CUSTOM_FONT = @"PingFangSC-Regular";
/** 苹方中粗字体*/
static NSString * const SYSTEM_BOLD_FONT = @"PingFangSC-Semibold";
/** 苹方中黑字体*/
static NSString * const SYSTEM_Medium_FONT = @"PingFangSC-Medium";
/** 自定义字体 */
static NSString * const CUSTOM_FONT = SYSTEM_CUSTOM_FONT;
/** 加粗字体*/
static NSString * const BOLD_FONT = SYSTEM_BOLD_FONT;
/** 阿里加粗 */
static NSString * const ALIBABAPUHUITI_HEAVY = @"AlibabaPuHuiTi_2_105_Heavy";
/** 阿里黑体 */
static NSString * const ALIBABAPUHUITI_BLACK = @"AlibabaPuHuiTi_2_115_Black";

注意事项
========================================

1. 导入方式：大部分工具类需要单独导入对应的头文件
2. 线程安全：部分工具类不是线程安全的，需要注意使用线程
3. 内存管理：使用完毕后注意释放资源，特别是音频播放、网络请求等
4. 权限要求：部分功能需要相应权限（如日历、定位等）
```


### 5. AI SDK（YCPlatformAI / YCAISDK）

- **使用库**：`YCPlatformAI`（对外门面 `YCAISDK`，`@objc` 可供 ObjC 引用）
- **适用场景**：图片处理（与后端 CMD 协作）、姿态识别（PoseNet）、实时语音转文字、音频文件转文字；可选模型资源下载缓存（**Cache** 子模块）
- **要求**：用字典描述一次任务（任务 ID、适配器链、`data`）；解析器生成请求并派发到适配器；`adapters` 多于一个时为**流水线**顺序执行；具体行为与版本以仓库 `YCPlatformAI.podspec` / 源码为准

**CocoaPods**

```ruby
pod 'YCPlatformAI'           # 默认 Core + Adapters + Cache
pod 'YCPlatformAI/Core'     # 仅核心（需自行保证依赖链）
```

**环境**：podspec 最低 iOS 10.0；`YCAISDK` 标注 iOS 11.0+；Swift 5.0；`poseRecognize` 需 iOS 13.0+（不足时 `adapterAvaliable` / 执行不生效）。

**适配器类型 `YCAISDKAdapterType`（由首个适配器决定请求子类）**：`image`（图片/姿态）、`text`、`media`（语音等）。

**适配器名（`adapters` 数组，`YCAISDKAdapter.rawValue`）**

| 枚举 case | rawValue | 说明 |
|-----------|----------|------|
| `imageProcess` | `imageProcess` | 图片处理（网络 CMD，需图片 URL 等） |
| `poseRecognize` | `poseRecognize` | 姿态识别 |
| `realAudioToText` | `realAudioToText` | 实时语音识别 |
| `audioFileToText` | `audioFileToText` | 本地/文件音频转文字 |

**核心 API**

```swift
// 发起任务；解析失败时回调为 taskError() 结构
YCAISDK.doTask(params: [String: Any], response: @escaping ([String: Any]) -> Void)

YCAISDK.taskStop(taskNumber: String)
YCAISDK.taskDestory(taskNumber: String)

YCAISDK.taskError()  // 解析失败等占位：[errorCode, errorMessage, taskNumber, ...]

YCAISDK.adapterAvaliable(name: String) -> Bool
```

**Cache（需链接 Cache subspec）**

```swift
YCAICache.downloadFile(from: [String], md5s: [String], names: [String])
// YCAISDK 上也有同名实例方法，内部转调 YCAICache
```

**任务参数 `params`（`YCAITaskParser`）**

| Key | 类型 | 必填 | 说明 |
|-----|------|------|------|
| `taskNumber` | String | 否 | 缺省为 `UUID().uuidString` |
| `adapters` | [String] | **是** | 至少一项；多项为 pipeline |
| `data` | [String: Any] | 否 | 缺省 `[:]`，各适配器读业务字段 |

`adapters` 为空则解析失败 → `taskError()`。

**`data` 与各适配器典型字段**

- **imageProcess**：`url` → 图片 URL；`process` → `[String]` 处理步骤；成功 `data` 为服务端 JSON。
- **poseRecognize**：`focal`（Float，默认 500）；成功常见键 `pose`、`distance`、`detail`。
- **realAudioToText**：`identifier` 语言（默认 `zh-CN`）；回调 `text`、`isEnd`。
- **audioFileToText**：`mediaData`（可选 Base64）、`audioFormat`（默认 `mp3`）、`identifier`（默认 `zh-CN`）、`localPath`（本地路径）；回调 `text`、`isEnd`。

**回调结构**

- 成功：`taskNumber` + `data`（即 `request.responseData`）
- 失败：`taskNumber` + `errorCode` + `errorMessage`（解析失败见 `taskError()`）

**示例**

```swift
import YCPlatformAI

// 图片处理
let params: [String: Any] = [
    "taskNumber": "demo-image-001",
    "adapters": [YCAISDKAdapter.imageProcess.rawValue],
    "data": [
        "url": "https://example.com/image.jpg",
        "process": ["step1", "step2"]
    ]
]
YCAISDK.doTask(params: params) { result in
    if let _ = result["errorCode"] as? Int { /* 失败 */ }
    else if let data = result["data"] as? [String: Any] { /* 成功 */ }
}

// 实时语音
YCAISDK.doTask(params: [
    "adapters": [YCAISDKAdapter.realAudioToText.rawValue],
    "data": ["identifier": "zh-CN"]
]) { result in
    guard let data = result["data"] as? [String: Any] else { return }
    let text = data["text"] as? String
    let isEnd = data["isEnd"] as? Bool
}
```

**扩展自定义能力**：实现 `YCAIAdapterInterface`，在 `YCAITaskFactory.fetchAdapter` 与 `YCAITaskParser.parse` 注册；按需扩展 `YCAISDKAdapter` / `adapterAvaliable`。

### 6. UI 组件库
- **使用库**：UI 各种分类，公共 UI 组件库
- **适用场景**：公共的 UI 效果和组件要用库里的组件
- **要求**：
- **用法**

```objc

YCPlatformUIKits UI组件总结
========================================

一、弹框组件 (AlertView)
----------------------------------------

1. YCCommonUIAlertView - 通用弹框组件 (Swift)
import YCPlatformUIKits

// 创建弹框配置
let alertConfig = YCCommonUIAlertViewConfig()
alertConfig.navigationType = .none
alertConfig.useDefaultStyle = true
alertConfig.defaultStyle.textContent = "这是弹框内容"
alertConfig.defaultStyle.cancelButtonTitle = "取消"
alertConfig.defaultStyle.confirmButtonTitle = "确定"
alertConfig.defaultStyle.cancelClicked = {
    print("点击了取消")
}
alertConfig.defaultStyle.confirmClicked = {
    print("点击了确定")
}
alertConfig.size = CGSize(width: 327, height: 192)

// 创建并显示弹框
let alertView = YCCommonUIAlertView(config: alertConfig, blankAreaHandle: nil, closeHandle: nil)
alertView.show()

// 关闭弹框
alertView.dismiss()


2. YCPOPAleretView - 弹出式弹框基类
#import "YCPOPAleretView.h"

// 继承自 YCPOPAleretView 创建自定义弹框
@interface MyAlertView : YCPOPAleretView
@end

@implementation MyAlertView
- (void)configUI {
    self.alertViewForLayout.layer.cornerRadius = 8.0;
    self.alertWidthForshow = 300;
    self.alertHeightForShow = 200;
}

- (void)showAlert {
    [super showAlert];
}

- (void)hideAlert {
    [super hideAlert];
}
@end


3. YCSimpleDialogAlertView - 简单对话框弹框
#import "YCSimpleDialogAlertView.h"

// 创建简单对话框
YCSimpleDialogAlertView *alert = [[YCSimpleDialogAlertView alloc] initWithTitle:@"标题" 
                                                                        message:@"消息内容" 
                                                                  confirmButton:@"确定" 
                                                                   cancelButton:@"取消"];
[alert show];
[alert setConfirmBlock:^{
    NSLog(@"点击了确定");
}];
[alert setCancelBlock:^{
    NSLog(@"点击了取消");
}];


4. YCDropUpAlertView - 从底部弹出的弹框
#import "YCDropUpAlertView.h"

// 创建底部弹出弹框
YCDropUpAlertView *dropUpAlert = [[YCDropUpAlertView alloc] init];
[dropUpAlert show];
[dropUpAlert hide];


5. YCNewCommonAlertView - 新版通用弹框
#import "YCNewCommonAlertView.h"

// 创建新版弹框
YCNewCommonAlertView *alert = [[YCNewCommonAlertView alloc] init];
[alert show];
[alert dismiss];


二、导航栏组件 (Navigation)
----------------------------------------

1. YCNavigationView - 导航栏视图
import YCPlatformUIKits

// 创建导航栏
self.navigationView = YCNavigationView.navigation(withTitle: "标题", 
                                                   navType: .backNoLine, 
                                                   popAction: { [weak self] in
    self?.navigationController?.popViewController(animated: true)
})

// 设置导航栏标题
self.navigationView?.title = "新标题"

// 添加右侧按钮
self.navigationView?.addRightButton(title: "完成") { [weak self] in
    // 点击完成按钮
}


三、加载组件 (Loading)
----------------------------------------

1. YCLoading - 加载指示器
#import "YCLoading.h"

// 显示加载动画
[YCLoading showLoadingInView:self.view];

// 显示带文字的加载动画
[YCLoading showLoadingWithText:@"加载中..." inView:self.view];

// 隐藏加载动画
[YCLoading hideLoadingInView:self.view];

// 隐藏所有加载动画
[YCLoading hideAllLoading];


四、空状态组件 (Empty Placeholder)
----------------------------------------

1. YCEmptyPlaceHolder - 空状态占位视图
#import "YCEmptyPlaceHolder.h"

// 创建空状态视图
YCEmptyPlaceHolder *emptyView = [[YCEmptyPlaceHolder alloc] initWithFrame:self.view.bounds];
emptyView.title = @"暂无数据";
emptyView.subtitle = @"请稍后再试";
emptyView.image = [UIImage imageNamed:@"empty_icon"];
[self.view addSubview:emptyView];

// 显示空状态
[emptyView show];

// 隐藏空状态
[emptyView hide];


五、自定义视图组件 (CustomView)
----------------------------------------

1. YCAvatarCircleView - 圆形头像视图
#import "YCAvatarCircleView.h"

// 创建圆形头像
YCAvatarCircleView *avatarView = [[YCAvatarCircleView alloc] initWithFrame:CGRectMake(0, 0, 60, 60)];
avatarView.image = [UIImage imageNamed:@"avatar"];
avatarView.borderWidth = 2.0;
avatarView.borderColor = [UIColor whiteColor];
[self.view addSubview:avatarView];


2. YCShadowCornerView - 阴影圆角视图
#import "YCShadowCornerView.h"

// 创建带阴影的圆角视图
YCShadowCornerView *shadowView = [[YCShadowCornerView alloc] initWithFrame:CGRectMake(0, 0, 100, 100)];
shadowView.backgroundColor = [UIColor whiteColor];
shadowView.cornerRadius = 8.0;
shadowView.shadowColor = [UIColor blackColor];
shadowView.shadowOpacity = 0.1;
shadowView.shadowOffset = CGSizeMake(0, 2);
shadowView.shadowRadius = 4.0;
[self.view addSubview:shadowView];


3. YCGuideView - 引导视图
#import "YCGuideView.h"

// 创建引导视图
YCGuideView *guideView = [[YCGuideView alloc] initWithFrame:self.view.bounds];
guideView.targetView = self.targetButton;
guideView.guideText = @"点击这里开始";
guideView.arrowDirection = YCGuideArrowDirectionDown;
[guideView showInView:self.view];

// 隐藏引导视图
[guideView hide];


4. YCHeightAdapterTextView - 自适应高度文本视图
#import "YCHeightAdapterTextView.h"

// 创建自适应高度的文本视图
YCHeightAdapterTextView *textView = [[YCHeightAdapterTextView alloc] initWithFrame:CGRectMake(0, 0, 300, 0)];
textView.text = @"这是一段文本";
textView.font = [UIFont systemFontOfSize:16];
textView.maxHeight = 200; // 最大高度
textView.minHeight = 40;  // 最小高度
[self.view addSubview:textView];


5. YCLaunchImageAdView - 启动页广告视图
#import "YCLaunchImageAdView.h"

// 创建启动页广告
YCLaunchImageAdView *adView = [[YCLaunchImageAdView alloc] initWithFrame:[UIScreen mainScreen].bounds];
adView.imageURL = @"http://example.com/ad.jpg";
adView.skipDuration = 5; // 跳过倒计时
[adView show];
[adView setSkipBlock:^{
    NSLog(@"点击了跳过");
}];
[adView setClickBlock:^{
    NSLog(@"点击了广告");
}];


6. YCRefreshFooterView - 刷新底部视图
#import "YCRefreshFooterView.h"

// 创建刷新底部视图
YCRefreshFooterView *footerView = [[YCRefreshFooterView alloc] init];
self.tableView.tableFooterView = footerView;
[footerView startLoading];
[footerView stopLoading];


7. YCSlider - 自定义滑块
#import "YCSlider.h"

// 创建自定义滑块
YCSlider *slider = [[YCSlider alloc] initWithFrame:CGRectMake(0, 0, 200, 20)];
slider.minimumValue = 0;
slider.maximumValue = 100;
slider.value = 50;
[slider addTarget:self action:@selector(sliderValueChanged:) forControlEvents:UIControlEventValueChanged];
[self.view addSubview:slider];


8. YCChoosePublisherAlertView - 选择发布者弹框
#import "YCChoosePublisherAlertView.h"

// 创建选择发布者弹框
YCChoosePublisherAlertView *alert = [[YCChoosePublisherAlertView alloc] init];
[alert show];
[alert setSelectBlock:^(NSString *publisher) {
    NSLog(@"选择了发布者：%@", publisher);
}];


六、分段控制器 (Segment)
----------------------------------------

1. YCSegmentController - 分段控制器
#import "YCSegmentController.h"

// 创建分段控制器
NSArray *titles = @[@"全部", @"进行中", @"已完成"];
YCSegmentController *segmentController = [[YCSegmentController alloc] initWithTitles:titles];
segmentController.frame = CGRectMake(0, 0, 300, 40);
segmentController.selectedIndex = 0;
[segmentController setSelectBlock:^(NSInteger index) {
    NSLog(@"选择了第 %ld 个分段", (long)index);
}];
[self.view addSubview:segmentController];


七、表格视图 (TableView)
----------------------------------------

1. YCTableView - 表格视图封装
#import "YCTableView.h"

// 创建表格视图
YCTableView *tableView = [[YCTableView alloc] initWithFrame:self.view.bounds style:UITableViewStylePlain];
tableView.delegate = self;
tableView.dataSource = self;
[self.view addSubview:tableView];

// 注册 Cell
[tableView registerClass:[MyCell class] forCellReuseIdentifier:@"MyCell"];

// 刷新数据
[tableView reloadData];


八、基础视图控制器 (ViewController)
----------------------------------------

1. YCBaseViewController - 基础视图控制器
#import "YCBaseViewController.h"

// 继承基础视图控制器
@interface MyViewController : YCBaseViewController
@end

@implementation MyViewController
- (void)viewDidLoad {
    [super viewDidLoad];
    // 自定义代码
}
@end


九、图片视图 (ImageView)
----------------------------------------

1. YCImageView - 图片视图封装
import YCPlatformUIKits

// 创建图片视图
let imageView = YCImageView()
imageView.frame = CGRect(x: 0, y: 0, width: 100, height: 100)
imageView.imageURL = "http://example.com/image.jpg"
imageView.placeholderImage = UIImage(named: "placeholder")
self.view.addSubview(imageView)


十、文本组件 (Text)
----------------------------------------

1. YCMathLabel - 数学公式标签
import YCPlatformUIKits

// 创建数学公式标签
let mathLabel = YCMathLabel()
mathLabel.frame = CGRect(x: 0, y: 0, width: 300, height: 100)
mathLabel.mathText = "x = \\frac{-b \\pm \\sqrt{b^2-4ac}}{2a}"
self.view.addSubview(mathLabel)


2. KatexView - KaTeX 数学公式视图
import YCPlatformUIKits

// 创建 KaTeX 视图
let katexView = KatexView()
katexView.frame = CGRect(x: 0, y: 0, width: 300, height: 100)
katexView.latexString = "E = mc^2"
self.view.addSubview(katexView)


十一、通用UI组件 (CommonUI)
----------------------------------------

1. YCCommonUIButton - 通用按钮
import YCPlatformUIKits

// 创建通用按钮
let button = YCCommonUIButton(type: .primary)
button.frame = CGRect(x: 0, y: 0, width: 100, height: 44)
button.setTitle("确定", for: .normal)
button.addTarget(self, action: #selector(buttonClicked), for: .touchUpInside)
self.view.addSubview(button)


2. YCCommonUISearchView - 搜索视图
import YCPlatformUIKits

// 创建搜索视图
let searchView = YCCommonUISearchView()
searchView.frame = CGRect(x: 0, y: 0, width: 300, height: 44)
searchView.placeholder = "请输入搜索内容"
searchView.onSearch = { text in
    print("搜索内容：\(text)")
}
self.view.addSubview(searchView)


3. YCCommonUIShareView - 分享视图
import YCPlatformUIKits

// 创建分享视图
let shareView = YCCommonUIShareView()
shareView.shareTitle = "分享标题"
shareView.shareContent = "分享内容"
shareView.shareImage = UIImage(named: "share_image")
shareView.shareURL = "http://example.com"
shareView.onShare = { platform in
    print("分享到：\(platform)")
}
shareView.show()


十二、插件UI系统 (PluginUI)
----------------------------------------

1. YCPluginUIContainer - 插件UI容器
import YCPlatformUIKits

// 创建插件容器
let container = YCPluginUIContainer()
container.frame = self.view.bounds
self.view.addSubview(container)

// 注册插件
container.registerPlugin(MyPlugin.self)

// 加载插件
container.loadPlugin(name: "MyPlugin")


2. YCPluginUIService - 插件UI服务
import YCPlatformUIKits

// 获取插件服务
let service = YCPluginUIService.shared

// 注册插件
service.registerPlugin(MyPlugin.self)

// 获取插件
let plugin = service.getPlugin(name: "MyPlugin")


使用示例总结
========================================

完整示例：创建带导航栏的页面
import YCPlatformUIKits

class MyViewController: UIViewController {
    override func viewDidLoad() {
        super.viewDidLoad()
        
        // 创建导航栏
        self.navigationView = YCNavigationView.navigation(withTitle: "我的页面", 
                                                           navType: .backNoLine, 
                                                           popAction: { [weak self] in
            self?.navigationController?.popViewController(animated: true)
        })
        
        // 添加右侧按钮
        self.navigationView?.addRightButton(title: "完成") { [weak self] in
            // 完成操作
        }
    }
}


完整示例：显示加载和空状态
#import "YCPlatformUIKits.h"

// 显示加载动画
[YCLoading showLoadingWithText:@"加载中..." inView:self.view];

// 模拟网络请求
dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(2.0 * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{
    [YCLoading hideLoadingInView:self.view];
    
    // 显示空状态
    YCEmptyPlaceHolder *emptyView = [[YCEmptyPlaceHolder alloc] initWithFrame:self.view.bounds];
    emptyView.title = @"暂无数据";
    emptyView.subtitle = @"请稍后再试";
    [self.view addSubview:emptyView];
    [emptyView show];
});


完整示例：显示弹框
import YCPlatformUIKits

// 创建弹框配置
let alertConfig = YCCommonUIAlertViewConfig()
alertConfig.navigationType = .none
alertConfig.useDefaultStyle = true
alertConfig.defaultStyle.textContent = "确定要删除吗？"
alertConfig.defaultStyle.cancelButtonTitle = "取消"
alertConfig.defaultStyle.confirmButtonTitle = "删除"
alertConfig.defaultStyle.confirmClicked = {
    // 执行删除操作
    print("已删除")
}
alertConfig.size = CGSize(width: 327, height: 192)

// 显示弹框
let alertView = YCCommonUIAlertView(config: alertConfig, blankAreaHandle: nil, closeHandle: nil)
alertView.show()


完整示例：使用分段控制器
#import "YCPlatformUIKits.h"

// 创建分段控制器
NSArray *titles = @[@"全部", @"进行中", @"已完成"];
YCSegmentController *segmentController = [[YCSegmentController alloc] initWithTitles:titles];
segmentController.frame = CGRectMake(0, 100, self.view.bounds.size.width, 40);
[segmentController setSelectBlock:^(NSInteger index) {
    // 根据选择的分段刷新数据
    [self reloadDataWithIndex:index];
}];
[self.view addSubview:segmentController];


完整示例：显示引导视图
#import "YCPlatformUIKits.h"

// 创建引导视图
YCGuideView *guideView = [[YCGuideView alloc] initWithFrame:self.view.bounds];
guideView.targetView = self.targetButton;
guideView.guideText = @"点击这里开始使用";
guideView.arrowDirection = YCGuideArrowDirectionDown;
guideView.onDismiss = ^{
    NSLog(@"引导视图已关闭");
};
[guideView showInView:self.view];

注意事项
========================================

1. 导入方式：
   - Swift 文件：import YCPlatformUIKits
   - Objective-C 文件：#import "YCPlatformUIKits.h" 或导入具体头文件

2. 内存管理：
   - 弹框组件使用完毕后记得调用 dismiss 或 hide 方法
   - 加载动画使用完毕后记得调用 hideLoading 方法

3. 线程安全：
   - UI 操作必须在主线程执行
   - 网络请求回调中更新 UI 需要切换到主线程

4. 适配问题：
   - 部分组件支持 iPad 和 iPhone 自适应
   - 注意不同屏幕尺寸下的布局调整

5. 权限要求：
   - 分享功能需要配置相应的 URL Scheme
   - 图片加载需要网络权限

```

### 7. 图片与资源
- **推荐库**：SDWebImage、YCLottie（动效）
- **适用场景**：常规网络图 SDWebImage，Lottie动效采用YCLottie


### 8. 网络请求
- **推荐库**：YCPlatformNetwork
- **适用场景**：创建自定义类并集成 YCMathRequest，类里面描述接口要使用的信息
- **要求**：域名的前缀都在 YCNetWorkURLUtil 文件的中设置，CMD 中默认使用前缀 HOST 为HTTP_REQUEST_HOST_Test
- **简单用法**

```objc
// 导入
import YCPlatformNetwork

// 创建一个YCMathRequest 子类
@interface FetchCmd : YCMathRequest
@end
@implementation FetchCmd
- (NSString *)requestUrl { return @"/api/path"; }

- (YTKRequestMethod)requestMethod {
    return YTKRequestMethodGET;
}

- (id)requestArgument {
    return @{
             @"problems": self.answers,
             @"isFinished": @(self.allDone)
             };
}

- (NSInteger)cacheTimeInSeconds {
    return 60 * 60 * 30 * 24;
}

- (NSTimeInterval)requestTimeoutInterval {
    return 1.5f;
}

@end

// 调用CDM发起请求范例 1
FetchCmd *cmd = [[FetchCmd alloc] init];
[cmd startWithCompletionBlockWithSuccess:^(__kindof YTKBaseRequest * _Nonnull request) {
    
} failure:^(__kindof YTKBaseRequest * _Nonnull request) {
    
}];

// 调用CDM发起请求范例 2
let cmd = YCDeviceSetInfoCMD.init()
var rac: RACSignal = cmd.rac_start()

rac = rac.flattenMap { (obj : Any) -> RACStream? in
    let request: YCMathRequest = obj as! YCMathRequest
    if request.responseJSONObject is NSArray  {
        return RACSignal.return(request.responseJSONObject)
    }else {
        return RACSignal.error(request.error)
    }
};
rac = rac.doNext { (obj : Any) in
}
rac = rac.doError { (obj : Any) in
    print("上报设备信息失败")
}

rac.subscribeNext { x in
    print("上报设备信息成功")
}

```

### 9. 路由注册
- **推荐库**：YCPlatformRouter
- **适用场景**：路由跳转统一走平台路由
- **要求**：APP 内部的路由前缀都是 ycmath://yangcong345.com/
- **简单用法**

```objc
// 路由自动注册
// 类实现 NSSwiftyLoadProtocol 和 YCRouterHandlerTargetProtocol 协议
// 实现 swiftyInitialize、routePattern、swiftyLoad、init!(routeParameters parameters: [String : Any]!) 方法
class YCAICameraVC: UIViewController, NSSwiftyLoadProtocol, YCRouterHandlerTargetProtocol {

    static func swiftyInitialize() {}
    
    static func routePattern() -> String! {
        "路由名称"
    }
    
    /// Swift路由注册
    public static func swiftyLoad() {
        SwiftyLoad.registerRouterClass(self)
    }
    
    @objc required init!(routeParameters parameters: [String : Any]!) {
        super.init(nibName: nil, bundle: nil)
    }
}

// 路由手动注册
[YCRouter addRoute:@"trainSchoolRank" handler:^BOOL(NSDictionary<NSString *,id> * _Nonnull parameters) {
    [self redirectWithPath:@"trainGlobalRank"
                    entries:@{}
                parameters:parameters];
    return YES;
}];
// 打开一个路由
[YCUIRouterController routeURL:@"ycmath://yangcong345.com/home?tab=discovery"];
```

### 10. 用户通用模型类-全局使用
- **推荐库**：YCPlatformDataShared
- **适用场景**：
YCUserInfoModel 用户信息模型类
YCUserManager  用户信息管理和维护

- **简单用法**

```objc

// 返回用户数据
[[YCUserFactory returnUserManager] returnUserInfo];
// 存储用户token
[[YCUserFactory returnUserManager] recordUserToken:token];
// 返回用户token
[[YCUserFactory returnUserManager] returnUserToken];
// 返回用户ID
[[YCUserFactory returnUserManager] returnUserID];
// 返回用户昵称
[[YCUserFactory returnUserManager] returnUserName];
// 返回用户学校数据
[[YCUserFactory returnUserManager] returnUserSchool];
// 返回用户学校名称
[[YCUserFactory returnUserManager] returnUserSchoolName];
// 是否是教师用户
[[YCUserFactory returnUserManager] IsUserTeacher];
// 是否绑定了 QQ
[[YCUserFactory returnUserManager] isBindQQ];
// 是否绑定了微信
[[YCUserFactory returnUserManager] isBindWechat];
// 用户是否登录了
[[YCUserFactory returnUserManager] isUserHasLogin];
// 清理本地用户信息
[[YCUserFactory returnUserManager] cleanLocalUserData];
// 清理NSUSerdefaults中的所有值
[[YCUserFactory returnUserManager] cleanAllUserDefaults];

// 用户信息模型
@interface YCUserInfoModel : NSObject <YCUserProtocol>

/** 用户id */
@property (nonatomic, copy) NSString *_id;
/** 昵称 */
@property (nonatomic, copy) NSString *nickname;
/** 用户名 */
@property (nonatomic, copy) NSString *name;
/** 邮箱 */
@property (nonatomic, copy) NSString *email;
/** 性别 */
@property (nonatomic, copy) NSString *gender;
/** 注册时间 */
@property (nonatomic, copy) NSString *registTime;
/** 用户手机号 */
@property (nonatomic, copy) NSString *phone;
/** 用户角色  role: { type: String, enum: [ 'student', 'teacher', 'editor', 'cbVisitor' ] */
@property (nonatomic, copy) NSString *role;
/** from: { type: String, enum: [ 'pc', 'ios', 'android', 'mobile', 'shadow'] */
@property (nonatomic, copy) NSString *from;
/** token信息 */
@property (nonatomic, copy) NSString *token;

@end

```

### 11. Vip模型类
- **推荐库**：YCPlatformDataShared
- **适用场景**：
YCUserInfoModel 用户信息模型类
YCUserManager  用户信息管理和维护

### 12. 下载与缓存
- **推荐库**：YCPlatformDownload
- **适用场景**：离线包、视频/文档下载、断点续传与缓存查询
- **简单用法**
YCVipModel Vip信息模型类
YCVipManager Vip信息管理和维护

```swift
// 导入
import YCPlatformDownload

// 全局下载管理
YCThunderSessionManager *sessionManager = [[YCThunderDownloadManager shared] returnManager:@"下载模块名"];
    self.sessionManager = sessionManager;
    //获取当前任务列表
    for (YCThunderDownloadTask *task in self.sessionManager.tasks.objectEnumerator) {
        //显示当前每个任务
    }
    [sessionManager progressOnMainQueue:NO :^(YCThunderSessionManager * _Nonnull manager) {
        DDLogDebug(@"任务更新进度了");
    }];
    [sessionManager successOnMainQueue:NO :^(YCThunderSessionManager * _Nonnull manager) {
        DDLogDebug(@"任务全部成功了");
    }];
    [sessionManager failureOnMainQueue:NO :^(YCThunderSessionManager * _Nonnull manager) {
        DDLogDebug(@"任务失败了");
    }];

// 创建下载任务
self.sessionManager!.download(URLString)?.progress { [weak self] (task:YCThunderDownloadTask) in
            guard let self = self else { return }
            self.printTask(task)
            }.success { [weak self] (task:YCThunderDownloadTask) in
                guard let self = self else { return }
                self.printTask(task)
                // 下载任务成功了
            }.failure { [weak self] (task:YCThunderDownloadTask) in
                guard let self = self else { return }
                self.printTask(task)
                if task.status == .suspended {
                    // 下载任务暂停了
                }
                if task.status == .failed {
                    // 下载任务失败了
                }
                if task.status == .canceled {
                    // 下载任务取消了
                }
                if task.status == .removed {
                    // 下载任务移除了
                }
            }.validateFile(code: "9e2a3650530b563da297c9246acaad5c", type: .md5, { [weak self] (task) in
                guard let self = self else { return }
                if task.validation == .correct {
                    TiercelLog("文件正确")
                } else {
                    TiercelLog("文件错误")
                }
            })
        
```

### 13. 本地存储与偏好
- **推荐库**：YCPlatformPreferenceManager（推荐）
- **适用场景**：用户偏好、开关位、轻量 Key-Value
- **简单用法**

```swift
import YCPlatformPreferenceManager

// 写入偏好
[YCPreferenceManager saveValueForKeyWithKey:"key" value:@"1" valueType:ObjectTypeO_string isUser:YES];
// 是否存在key
[YCPreferenceManager isValueExitWithKey:"key" isUser:YES];
// 获取偏好
[YCPreferenceManager valueForKeyWithKey:@"YCCacheLikeData" valueType:ObjectTypeO_array isUser:YES];
```

### 14. 日志
- **推荐库**：YCPlatformDiagnosis
- **适用场景**：运行时调试与灰度问题排查；统一崩溃上报；按平台规范打点日志
- **简单用法**

```objc

以下是 Object-C 语言下发送的格式：
// 引入库
@import YCPlatformDiagnosis;

// 致命日志
YCLOG_DEV_FATAL(eventPoint, category, content)
// 警告日志
YCLOG_DEV_WARNING(eventPoint, category, content)
// 常规日志
YCLOG_DEV_INFO(eventPoint, category, content)
// 调试日志
YCLOG_DEV_DEBUG(eventPoint, category, content)
// 详细日志
YCLOG_DEV_VERBOSE(eventPoint, category, content)

以下是 Swift 语言发送的格式：

import YCPlatformDiagnosis

// 常规日志
YCLog.dev_info(withEventPoint: "clickFirstPrivateAlert", category: "Login", content: YCLog.logObject(toJsonString: ["position": "button"]))
```

### 15. 视频播放
- **推荐库**：YCPlatformVideoBusiness
- **适用场景**：统一播放器入口与业务插件；动效短视频用 VAP
- **简单用法**

```swift
// 导入统一业务播放器
@import YCPlatformVideoBusiness;

// 创建播放实例
YCBusinessPlayerVC *playerVC = [[YCBusinessPlayerVC alloc] initWithRouteParameters:resultDic source:@"newuser"];

@weakify(self);
[[playerVC rac_finishPlayer] subscribeNext:^(id x) {
    @strongify(self);
    // NSLog(@"SK----视频结束");
}];
[[playerVC rac_playerDidLoad] subscribeNext:^(id x) {
    @strongify(self);
}];
[[playerVC rac_containerChangeOrientation] subscribeNext:^(id x) {
    @strongify(self);
}];
[[playerVC rac_playerPlayToEnd] subscribeNext:^(id x) {
    @strongify(self);
}];
```

### 16. 响应式框架
- **推荐库**：ReactiveCocoa， RxSwift
- **适用场景**： OC用ReactiveCocoa；Swift用RxSwift

### 17. 其他基础能力
- **工具**：IQKeyboardManager（键盘）、MBProgressHUD（提示）、MJRefresh（列表刷新）、BeeHive（解依赖）、WebViewJavascriptBridge（JSBridge）
- **用法**：按原库文档的最小示例接入，避免重复封装

### 18. 代码约定
- **命名**：类型名使用完整语义词；UI 后缀为 View/VC；管理器使用 Manager
- **目录**：按功能域分层（VC/VM/View/Models/Utils/Managers）
- **注释**：只写关键非显然信息（边界、约束、原因）
- **错误处理**：优先早返回，避免深层嵌套
- **线程**：UI 操作在主线程；耗时在后台队列

### 19. 埋点与统计
- **推荐库**：YCPlatformDataTrack
- **适用场景**：事件/页面曝光/属性上报，遵循平台埋点规范
- **简单用法**

```swift
import YCPlatformDataTrack

// 事件
YCDataTrack.event(name, category: "dev", eventValue: ["user":"111"])
```

### 20. 最小场景清单
- **UI**：SwitchUI
- **AI**：YCPlatformAI（YCAISDK）
- **视频**：YCPlatformBusinessVideo
- **下载**：YCPlatformDownload
- **偏好**：YCPlatformPreferenceManager
- **日志**：YCPlatformDiagnosis
- **埋点**：YCPlatformDataTrack
- **分享**：YCPlatformShare
- **内购**：YCPlatformIAPManager