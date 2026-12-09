"""
调用jenkins打包，代码为安卓灰度测试包，线上-迭代回归
"""
import jenkins
import time
import requests

# Jenkins 服务器配置
JENKINS_URL = "https://jenkins.yc345.tv"  # 使用 Jenkins 服务器的根 URL
JENKINS_USERNAME = "yueshuai"
JENKINS_PASSWORD = "Ys.529002"
JOB_NAME = "BAIDU_OM_Android_CI_Line1"  # Jenkins 任务名称

# 分支
BRANCH_TAG_NAME = "v7.114.0_homework"

# 构建参数
build_params = {
    "BRANCH_TAG": "branch",  # 编译类型
    "BRANCH_TAG_NAME": BRANCH_TAG_NAME,  # 分支名称
    "ORIENTAION": "vertical",  # 竖屏
    "CHANNEL": "guanghetv",  # 渠道
    "OTHER_CHANNEL": "guanghetv",  # 其他需要编译的渠道
    "IS_REINFORCE": "no",  # 是否使用百度加固
    "PAD": "false",  # pad模块是否参与编译，注意：需要字符串
    "ARM": "all",  # 请选择包含的arm版本
    "APP_NAME": "洋葱学园",  # 请选择应用名称
    "BUILD_ENV": "debug",  # 请选择需要编译的类型
    "SONIC": "false",  # 是否上传SONIC平台，注意：需要字符串
    "SONIC_PROJECT_ID": "app组",  # 选择所属项目
    "SONIC_SUITE_ID": "1",  # 测试用例管理下的测试套件ID
    "REMARK": "无",  # 请输入备注信息，会跟随钉钉通知一起发送
    "NOTIFICATION": "mobile",  # 需要通知的群
    "JDK_VERSION": "jdk17.0.6",  # 选择构建版本
    "UPLOAD_SERVER": "蒲公英",  # 上传到哪个服务器 葱信子 蒲公英
    "MASTER_CHECK": "否",  # 是否检查当前分支包含master最新代码
    "OTHER_ENV": "true"  # 是否打其他包，仅testonline包有效，注意：需要字符串
}

# 连接到 Jenkins 服务器
try:
    # 检查网络连接
    response = requests.get(JENKINS_URL, auth=(JENKINS_USERNAME, JENKINS_PASSWORD), timeout=10)
    if response.status_code != 200:
        print(f"无法访问 Jenkins 服务器: {JENKINS_URL}")
        print("请检查网络连接和 Jenkins 服务器 URL")
        exit(1)

    server = jenkins.Jenkins(JENKINS_URL, username=JENKINS_USERNAME, password=JENKINS_PASSWORD)
    print(f"已连接到 Jenkins 服务器: {JENKINS_URL}")

    # 检查任务是否存在
    job_info = server.get_job_info(JOB_NAME)
    print(f"任务 {JOB_NAME} 已找到，准备触发构建...")

    # 触发任务并传递参数
    next_build_number = server.get_job_info(JOB_NAME)['nextBuildNumber']
    server.build_job(JOB_NAME, parameters=build_params)
    print(f"任务 {JOB_NAME} 已触发，构建编号: {next_build_number}")

    # 等待任务开始
    print("等待任务开始...")
    while True:
        try:
            build_info = server.get_build_info(JOB_NAME, next_build_number)
            break
        except jenkins.JenkinsException:
            print("任务尚未开始，继续等待...")
            time.sleep(5)

    # 等待任务完成
    print("等待任务完成...")
    while True:
        build_info = server.get_build_info(JOB_NAME, next_build_number)
        if build_info['building']:
            print("任务仍在运行...")
            time.sleep(10)  # 每 10 秒检查一次
        else:
            print(f"任务完成，结果: {build_info['result']}")
            break

    # 获取构建日志
    # build_log = server.get_build_console_output(JOB_NAME, next_build_number)
    # print("构建日志:")
    # print(build_log)

except jenkins.JenkinsException as e:
    print(f"发生错误: {e}")
    print("请检查以下内容:")
    print("- Jenkins 服务器 URL 是否正确")
    print("- 用户名和密码是否具有足够的权限")
    print("- 网络连接是否正常")
    print("- 参数名称是否与 Jenkins 任务中定义的参数一致")

except requests.exceptions.RequestException as e:
    print(f"网络连接错误: {e}")
    print("请检查网络连接和 Jenkins 服务器 URL")
