# YCMath-iOS 项目规范 · Objective-C 版

> 在已读同目录 `common.md` 的前提下使用。写 **OC** 时以本文件示例为准。  
> 新建页面优先 Swift + SwitchUI；本分册用于 **维护 OC 存量**、**RBusiness / 桥**、以及模块内已有 OC 风格。

## 导入习惯

```objc
#import <UIKit/UIKit.h>
#import <YCPlatformScreen/YCPlatformScreen.h>   // 或工程统一头
#import "YCPlatformTools.h"
#import "YCPlatformNetwork.h"
#import "YCPlatformUIKits.h"
// 路由 / 用户等按模块现有 import 方式
```

## UI 与布局

- OC 页面继续用 **Frame** 或 **YogaKit**，与周边文件一致，**不要**在 OC 页硬上 SwitchUI/SwiftUI
- 横竖屏要处理顶部/底部安全区及左右安全区变化
- 断点概念同公共文档的 `YCBreakPointType`

```objc
#import <YCPlatformScreen/YCPlatformScreen.h>

YCBreakPointType type = YCUIBreakPointTools.shared.currType;
UIInterfaceOrientationMask orientation = YCUIBreakPointTools.shared.currOrientation;

[YCUIBreakPointTools.shared addBreakPointChangeObserveWithIdentifer:@"key" block:^(YCBreakPointType type) {
    // fold / sm / pad_sm / pad_md / pad_lg
}];
```

> 具体 API 命名以头文件为准（Observe 方法名可能因桥接略有差异）。

## 网络请求（OC CMD）

- 继承 `YCMathRequest`；路径不含 Host
- 专项 skill：`create-http-command`（Swift 模板多，OC 按下列形状对齐现有 CMD）

```objc
@interface YCExampleCMD : YCMathRequest
@property (nonatomic, copy) NSString *userId;
@end

@implementation YCExampleCMD

- (NSString *)requestUrl {
    return @"usercore/user/info";
}

- (YTKRequestMethod)requestMethod {
    return YTKRequestMethodPOST;
}

- (id)requestArgument {
    NSMutableDictionary *params = [NSMutableDictionary dictionary];
    if (self.userId.length) {
        params[@"userId"] = self.userId;
    }
    return params;
}

@end

// 调用
YCExampleCMD *cmd = [[YCExampleCMD alloc] init];
[cmd startWithCompletionBlockWithSuccess:^(__kindof YTKBaseRequest *request) {
} failure:^(__kindof YTKBaseRequest *request) {
}];
```

也可使用工程内已有的 `rac_start`（ReactiveCocoa）模式，与同目录 CMD 保持一致。

## 路由

- App 内前缀：`ycmath://yangcong345.com/`
- 自动注册多在 Swift 侧 `SwiftyLoad`；OC 侧常见 **手动注册** 或跳转已有 pattern

```objc
[YCRouter addRoute:@"trainSchoolRank" handler:^BOOL(NSDictionary<NSString *,id> *parameters) {
    // 处理 parameters，跳转目标页
    return YES;
}];

[YCUIRouterController routeURL:@"ycmath://yangcong345.com/home?tab=discovery"];
```

## H5 / Riki 业务增强（多为 OC）

- 实现：`YCMath-iOS/Utils/RikiBusinessHandler/Business/RBusiness/RBusiness_*.m`
- 映射：`YCNewBridgeMap.json`
- 方法形态：

```objc
+ (void)yourBridgeMethod:(id)data
                 success:(SuccessBlock)success
                 failure:(FailureBlock)failure {
    if (data && ![data isKindOfClass:[NSDictionary class]]) {
        failure(@"参数类型错误");
        return;
    }
    // ...
    success(@{ @"state": @"ok" });
}
```

专项 skill：`add-h5-bridge-enhancement`。

## 工具库（OC API 摘要）

平台工具集中在 `YCPlatformTools`，典型用法为 OC 头文件 + 单例/类方法，例如：

```objc
#import "YCAudioPlayTool.h"
[[YCAudioPlayTool sharedInstance] playAudioWithPath:@"audio.mp3"];
[[YCAudioPlayTool sharedInstance] stopPlay];

#import "YCFloatOperation.h"
CGFloat sum = [YCFloatOperation addFloat:0.1f withFloat:0.2f];
```

完整类列表与示例见同目录 `full.md` §4（工具库大段）。

## UI 组件库

```objc
#import "YCPlatformUIKits.h"
// 或具体头文件；弹框 / 按钮等与同模块现有用法一致
```

Swift 文件则 `import YCPlatformUIKits`。

## 响应式

- OC 推荐 **ReactiveCocoa**（`RACSignal` / `rac_start` 等）
- 注意 `weakify` / 订阅生命周期，避免循环引用

## 用户信息

```objc
// YCUserInfoModel / YCUserManager（YCPlatformDataShared）
// 读写字段与同模块现有代码对齐，不直接散落 NSUserDefaults 存敏感信息
```

## 日志

- 使用工程统一日志宏/工具，不在业务里 `NSLog` 刷屏；新增日志保持与周边一致
