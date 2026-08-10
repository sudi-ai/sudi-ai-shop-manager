# 号码趣味测评

一个适合直播互动和娱乐展示的手机尾号趣味测评项目。输入手机号后 4 位，程序会根据稳定的本地算法生成预估价值、评级、号码类型与使用建议，并通过动画和音效增强揭晓过程。

> 所有结果仅供娱乐，没有科学依据或市场定价依据，请勿据此消费、交易或作出其他决策。

## 主要功能

- 仅允许输入 4 位数字，同一号码会得到稳定结果
- 识别四连号、三同号、顺子、对称号、循环号和双对等组合
- 3 秒悬念倒计时和减速金额滚动揭晓
- 普通、优质、稀有号码使用不同强度的闪屏、彩纸和音效
- 自动记录当前最高价值并显示“榜首易主”提示
- 展示本轮进度、已测人数与当前最高值
- 每 10 个号码自动进行冠军结算和皇冠颁奖
- 支持历史榜单、本地保存、复制最新结果和一键静音
- 提供 V1 安装脚本、V2 单页版本及早期 Python/Tkinter 源码

## 项目结构

```text
.
├── v1_payload/
│   ├── app.html          # V1 主程序（包含增强特效）
│   ├── INSTALL.vbs       # Windows 安装脚本
│   ├── START_APP.vbs     # 应用启动脚本
│   └── UNINSTALL.vbs     # 卸载脚本
├── v2.html               # V2 独立 HTML 版本
├── v1_source.py          # 早期 Python/Tkinter 版本源码
├── build_v1_effects.sed  # IExpress 安装包构建配置
└── inspect_installer.py  # 安装包检查辅助脚本
```

## 直接运行

无需安装第三方依赖。使用 Edge、Chrome 等现代浏览器打开 `v1_payload/app.html` 或 `v2.html` 即可运行。

V1 的启动脚本会优先使用 Microsoft Edge 的应用模式打开页面：

```powershell
wscript.exe .\v1_payload\START_APP.vbs
```

## 构建 Windows 安装包

项目使用 Windows 自带的 IExpress 工具封装 V1：

```powershell
iexpress.exe /N .\build_v1_effects.sed
```

构建配置默认从 `v1_payload` 收集主程序和安装脚本。生成的 `.exe` 属于构建产物，不提交到源码仓库。

## 隐私与安全

- 测评完全在本机浏览器中运行，不上传用户输入
- 项目不需要 API Key、账号或网络服务
- `.env`、密钥、凭据以及生成的安装包已通过 `.gitignore` 排除

## 环境要求

- Windows 10/11
- Microsoft Edge、Google Chrome 或其他现代浏览器
- 构建安装包时需要系统自带的 IExpress

## 许可证

当前仓库未声明开源许可证。未经项目所有者许可，请勿将代码用于商业再分发。
