# LTR Android 稳定性自动化测试

基于 **Python + Appium** 实现的 Android 系统稳定性自动化测试工程，
用例来源：`LTR_TestCase_Global.xlsx`（工作表"稳定性用例"）。

共覆盖文档中的 **28 条用例**（Stability_01 ~ Stability_36），
按文档"循环次数"列自动展开为 **279 个测试项**。

---

## 一、目录结构

```
ltr_android_auto/
├── config.py                 ← 【配置区①】设备 / 语言 / 循环次数 / 跳过开关 / 包名 / 测试数据
├── locators.py               ← 【配置区②】元素定位（中英文双语候选，换机型主要改这里）
├── run.py                    ← 一键运行入口（带环境自检 + HTML 报告）
├── pytest.ini                ← pytest 配置
├── requirements.txt          ← Python 依赖
│
├── core/                     ← 基础设施层（一般不需要改）
│   ├── logger.py             日志（控制台 + 文件）
│   ├── adb.py                adb 封装（设备信息、WiFi/蓝牙状态、联系人库校验等）
│   ├── driver.py             Appium 会话创建、应用启动与失败提示
│   └── base_page.py          页面基类：多候选定位、轮询等待、点击、输入、滑动、弹窗、截图
│
├── pages/                    ← 页面对象层（按功能分块，每个 App 一个模块）
│   ├── common_page.py        通用：开应用 / 回桌面 / 最近任务 / 弹窗
│   ├── contacts_page.py      联系人        contacts_page  ...
│   ├── dialer_page.py        电话 / 拨号
│   ├── messaging_page.py     信息
│   ├── camera_page.py        相机
│   ├── gallery_page.py       图库
│   ├── video_page.py         视频
│   ├── music_page.py         音乐
│   ├── browser_page.py       浏览器
│   ├── email_page.py         邮件
│   ├── maps_page.py          地图
│   ├── settings_page.py      设置（WiFi / 蓝牙 / 预置条件）
│   ├── files_page.py         文件管家
│   ├── calendar_page.py      日历
│   ├── clock_page.py         时钟（闹钟）
│   ├── recorder_page.py      录音机
│   ├── theme_page.py         主题 / 壁纸
│   └── launcher_page.py      桌面 / 应用启动 / 应用切换
│
├── tests/                    ← 用例层（每条文档用例一个 test 函数）
│   ├── conftest.py           pytest 装置：会话、循环参数化、失败截图与页面源码
│   ├── _support.py           跳过标记（SIM / 登录）与环境异常降级
│   ├── test_01_contacts.py           Stability_01
│   ├── test_02_calls.py              Stability_02 / 03 / 29
│   ├── test_03_messaging.py          Stability_04
│   ├── test_04_camera.py             Stability_08 / 09 / 10
│   ├── test_05_gallery.py            Stability_11 / 12
│   ├── test_06_media.py              Stability_13 / 14 / 15 / 17
│   ├── test_07_browser.py            Stability_18 / 19
│   ├── test_08_email.py              Stability_24 / 25
│   ├── test_09_maps.py               Stability_26
│   ├── test_10_network_settings.py   Stability_27 / 28
│   ├── test_11_files.py              Stability_30
│   ├── test_12_calendar_clock.py     Stability_31 / 32 / 33 / 34
│   └── test_13_app_launch.py         Stability_35 / 36
│
└── output/                   ← 运行产物（自动创建）
    ├── logs/                 日志
    ├── screenshots/          截图（按用例/循环分目录）
    ├── pagesource/           失败时的页面 XML（补定位用）
    └── report_*.html         HTML 报告
```

分层思路：**配置 / 定位 → 基础设施 → 页面对象 → 用例**。
改数据只动 `config.py`，改定位只动 `locators.py`，改步骤只动 `tests/`。

---

## 二、环境准备

### 1. 安装 Appium Server 与驱动

```bash
npm install -g appium
appium driver install uiautomator2
appium driver list --installed      # 应能看到 uiautomator2
appium --address 127.0.0.1 --port 4723
```

> Appium 2 / 3 / 4 的服务地址默认是 `http://127.0.0.1:4723`，
> **不需要** `/wd/hub` 后缀。本工程已在 Appium 4.0.2 + uiautomator2 10.4.0 上验证。

### 2. 准备 Android 设备

- 打开"开发者选项 → USB 调试"，连上电脑并允许调试
- 确认能看到设备：

```bash
adb devices          # 状态必须是 device
```

### 3. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 4. 环境自检

```bash
python run.py --smoke -k Stability_08 --no-report
```

`run.py` 会先检查 adb 与 Appium，连不上会直接告诉你缺什么。

---

## 三、配置区说明（`config.py`）

顶部就是配置区，按注释改即可，最常用的几项：

| 配置项 | 说明 |
|---|---|
| `APPIUM_SERVER_URL` | Appium 地址 |
| `DEVICE_UDID` | 设备序列号；留空自动取唯一在线设备 |
| `ADB_PATH` | adb 不在 PATH 时填绝对路径 |
| `UI_LANGUAGE` | `auto` / `zh` / `en`，只影响**先试哪种语言**的文案 |
| `LOOP_COUNTS` | 各用例循环次数（来自文档） |
| `LOOP_SCALE` | 循环次数缩放，`0.1` 表示只跑十分之一 |
| `MAX_LOOP_PER_CASE` | 单用例循环上限，调试时设 `1` |
| `DURATION_SCALE` | 时长缩放，影响所有"播放 3 分钟""保持通话 30s"等 |
| `SKIP_REQUIRE_SIM` | 需要 SIM 卡的用例是否跳过 |
| `SKIP_REQUIRE_LOGIN` | 需要登录账号的用例是否跳过 |
| `APPS` | 各应用的包名 / 启动 Activity（换机型主要改这里） |
| `TEST_CONTACT_NAME` 等 | 测试数据（见下方注意事项） |

### 换机型怎么改

1. 查包名：`adb shell pm list packages`
2. 查启动入口：
   ```bash
   adb shell cmd package query-activities --brief \
       -a android.intent.action.MAIN -c android.intent.category.LAUNCHER
   ```
3. 把对应的 `package` / `activity` 填进 `config.APPS`。

`APPS` 里每个应用都支持 `fallbacks`（候选包名），
第一个启动失败会自动尝试后面的，适合多机型共用一套脚本。

---

## 四、定位配置区说明（`locators.py`）

每个元素是"**一组**候选定位"，查找时按顺序尝试，第一个找到的就用：

```python
"contacts.fab_create": [
    rid("com.google.android.contacts:id/floating_action_button"),  # 最稳
    t(*T("创建联系人", "Create contact")),                          # 中英文兜底
],
```

- `T("中文", "English")` —— 生成双语候选，顺序由 `UI_LANGUAGE` 决定
- `rid(...)` / `d(...)` / `t(...)` / `x(...)` —— 分别是 id / 描述 / 文案 / 自定义 XPath
- 想调整优先级：把某个候选提到前面
- 定位失败时：从 `output/pagesource/` 里找到对应 XML，
  把里面的 `resource-id` / `text` / `content-desc` 复制过来加一条候选即可，
  **不需要改用例代码**

### 关于本机（Android 16）的一个特殊现象

部分机型/系统上 Appium 的 `page_source` 返回的 XML 里 `text` 是空的，
但按 `@text` 用 XPath 查找**是正常的**。本工程因此只用 XPath/id 查找，
不依赖 `page_source` 做判断；失败留存的页面源码建议以
`adb shell uiautomator dump` 的结果为准（Appium 会话进行中无法执行该命令，
可在用例结束后单独抓）。

---

## 五、运行方式

```bash
# 完整执行（按文档循环次数，耗时长）
python run.py

# 快速验证：每条用例只跑 1 次，所有等待缩短到 5%
python run.py --smoke

# 只跑某几条
python run.py -k Stability_01
python run.py -k "Stability_08 or Stability_10"

# 只做环境连通性验证（不生成报告）
python run.py --smoke -k Stability_08 --no-report

# 指定设备 / 调整循环与时长
python run.py --udid <序列号>
python run.py --loops 3
python run.py --duration-scale 0.1

# 打开被跳过的 SIM 卡用例（把 config.SKIP_REQUIRE_SIM 改成 False 后）
python run.py -k Stability_02

# 直接用 pytest（不加报告时）
pytest tests -k Stability_18
```

### 常用命令参数

| 参数 | 作用 |
|---|---|
| `--smoke` | 每条用例 1 次 + 等待缩到 5%（约几十秒跑完一条） |
| `--loops N` | 统一覆盖循环次数 |
| `--duration-scale X` | 时长缩放系数，`0.1` = 十分之一 |
| `--udid` | 指定设备 |
| `--language` | `auto` / `zh` / `en` |
| `--no-report` | 不生成 HTML 报告 |
| `--appium-url` | 临时指定 Appium 地址 |

`-k` / `-m` / `--lf` 等其余参数会原样转给 pytest。

### 测试项 ID 格式

每个循环都会展开成一个独立测试项，ID 里带用例编号，便于精确筛选：

```
tests/test_12_calendar_clock.py::test_clock[Stability_32-loop01]
tests/test_02_calls.py::test_call[Stability_02-loop07]
```

所以 `-k Stability_32` 就只跑时钟用例，`-k "Stability_01 or Stability_08"` 跑两条。

---

## 六、用例覆盖与依赖

| 用例 | 名称 | 循环 | 依赖 | 默认 |
|---|---|---|---|---|
| Stability_01 | 联系人 | 20 | — | 执行 |
| Stability_02 | 通话 | 20 | SIM 卡 | **跳过** |
| Stability_03 | 通话记录中拨打电话 | 10 | SIM 卡 | **跳过** |
| Stability_04 | 信息 | 10 | SIM 卡 | **跳过** |
| Stability_08 | 相机/拍照 | 20 | — | 执行 |
| Stability_09 | 相机分享照片 | 5 | 登录 Skype/Facebook | **跳过** |
| Stability_10 | 相机/摄像 | 20 | — | 执行 |
| Stability_11 | 图库 | 5 | 设备内有图片 | 执行（无图自动跳过） |
| Stability_12 | 图库照片删除 | 3 | ≥5 张图片 | 执行（无图自动跳过） |
| Stability_13 | 视频（默认播放器） | 10 | 设备内有视频 | 执行（无视频自动跳过） |
| Stability_14 | 视频（在线视频） | 1 | 联网 + YouTube | 执行（无网自动跳过） |
| Stability_15 | 音乐播放 | 10 | 音频 + 可用播放器 | 执行（不可用自动跳过） |
| Stability_17 | 音乐后台播放 | 2 | 同上 | 执行（不可用自动跳过） |
| Stability_18 | 浏览器（浏览网页） | 20 | 联网 | 执行 |
| Stability_19 | 浏览器（播放在线视频） | 1 | 联网 | 执行（无网自动跳过） |
| Stability_24 | 发送邮件 | 10 | 登录邮箱 | **跳过** |
| Stability_25 | 查看邮件 | 5 | 登录邮箱 | **跳过** |
| Stability_26 | 地图 | 2 | 联网 + GPS | 执行（无网自动跳过） |
| Stability_27 | wifi 连接 | 10 | 已连 WiFi | 执行 |
| Stability_28 | 蓝牙 wifi 开关 | 20 | — | 执行 |
| Stability_29 | 通话过程中浏览网页 | 5 | SIM 卡 | **跳过** |
| Stability_30 | 文件管家 | 10 | 测试文件 | 执行 |
| Stability_31 | 日历 | 5 | — | 执行 |
| Stability_32 | 时钟 | 5 | — | 执行 |
| Stability_33 | 录音机 | 5 | 麦克风权限 | 执行 |
| Stability_34 | 主题 | 5 | — | 执行 |
| Stability_35 | 应用启动 | 20 | — | 执行 |
| Stability_36 | 应用切换 | 20 | — | 执行 |

### 三种"跳过"的区别（报告里可以清楚区分）

1. **配置跳过**：`SKIP_REQUIRE_SIM` / `SKIP_REQUIRE_LOGIN` 打开时的用例 → 显示 `SKIPPED`
2. **环境跳过**：设备没网、没图片、没视频、应用不存在 → 运行时 `pytest.skip`，带原因
3. **失败**：产品行为不符合用例检查点 → `FAILED`，附截图与页面源码

---

## 七、产物与报告

运行后 `output/` 下：

- `report_<时间戳>.html` —— 单文件 HTML 报告（含通过/跳过/失败、耗时、失败截图内嵌）
- `logs/ltr_<时间戳>.log` —— 完整运行日志（每个步骤都有记录）
- `screenshots/<用例>/<循环>/` —— 截图，失败时命名为 `FAILED_*.png`
- `pagesource/FAILED_*.xml` —— 失败现场页面

失败时 `conftest.py` 会自动截图、存页面、并挂进报告，不用另外开日志找现场。

---

## 八、耗时说明

文档里循环次数较大（多为 10~20 次），且含长时间步骤
（在线视频 30 分钟、音乐后台 20 分钟、本地视频 3 分钟等）。
按默认配置全量跑完是**数小时**级别，建议：

- 先 `--smoke` 验证环境与定位
- 再 `--loops 3` 做小批量回归
- 最后按需放开全量（或 `--duration-scale` 调短媒体类时长）

单条用例的平均耗时主要受设备性能与 XPath 查找影响，
`--smoke` 模式下单条约 2~5 分钟。

---

## 九、常见问题

**1. 连不上 Appium**
```
无法连接 Appium 服务 ... 请检查 ...
```
先确认 `appium --address 127.0.0.1 --port 4723` 已启动，
且 `appium driver list --installed` 里有 `uiautomator2`。

**2. `没有检测到在线 Android 设备`**
`adb devices` 状态不是 `device`。重新插拔、在手机上点"允许 USB 调试"，
或 `adb kill-server && adb start-server`。

**3. 某条用例一直报"应用启动失败"**
包名/Activity 与该机型不匹配，按"换机型怎么改"更新 `config.APPS`。
错误信息里会列出所有尝试过的候选包名。

**4. 某一步一直报"找不到元素 ..."**
按报错里的候选定位去对照实际界面，在 `locators.py` 对应键里补一条候选。
失败时留下的截图和页面源码可以直接对照。

**5. 联系人用例失败并提示姓名被重排**
Google 通讯录会把带空格的姓名拆成"名/姓"，列表里显示成"姓, 名"。
`config.TEST_CONTACT_NAME` 请使用**不含空格**的单词（默认 `LTRAuto`）。
本工程对新建/删除的校验直接查联系人数据库，不受列表是否滚动到影响。

**6. WiFi / 蓝牙用例失败**
部分机型关闭蓝牙需要系统权限，脚本此时会用 `adb shell cmd bluetooth_manager`
兜底；若仍失败，属于系统限制，可在报告中标注为已知限制。

**7. 测试数据残留**
联系人用例每次循环会自己创建并删除。若中途被打断，
可用下面命令清理测试联系人：

```bash
adb shell content query --uri content://com.android.contacts/contacts \
  --projection _id:display_name | grep LTRAuto
adb shell content delete --uri content://com.android.contacts/contacts/<id>
```

---

## 十、已知限制

- 用例文档的"预置条件"里，**灭屏时间 / 语言 / 时区 / 联系人预置 / 开发者选项**
  属于设备环境设置，工程提供 `SettingsPage.ensure_never_sleep()` 等方法
  （基于 adb，可重复执行），也可以用 `tools/prepare_device.py` 一次性配置，
  但**不会在跑用例时自动修改**你的设备，避免误改测试机。
- 主题用例：多数机器没有独立主题 App，脚本走系统壁纸应用
  `com.android.wallpaper/.picker.CategoryPickerActivity` 或"设置 → 显示 → 壁纸和风格"，
  两条路都不通时会 **SKIP** 而不是失败。壁纸是否真正更换无法用 UI 属性严格判定，
  仅校验应用过程无异常。
- 文件管家用例：Files by Google 没有"复制 → 粘贴"的剪贴板模型，
  脚本按等价操作实现为"长按文件 → ⋮ → 复制到 → 新建目标文件夹"，
  并用 adb 校验目标文件夹已生成。
- 应用切换用例：依赖系统"最近任务"保留卡片，若系统提前回收会跳过并说明。
- 在线视频 / 地图 / 邮件等需要账号或网络的用例，在环境不具备时以 **SKIP** 结束，
  不会记为失败。
- 浏览器（Chrome）页面元素极多，`uiautomator2` 偶尔会因 instrumentation 崩溃
  导致会话失效。`tests/conftest.py` 已在下一条用例开始前自动探测并重建会话
  （README 顶部"会话恢复"）；若频繁发生，建议把浏览器类用例单独分批执行。

### 会话恢复机制

`tests/conftest.py` 里的 `driver_holder` 持有会话，并在每条用例开始前做一次轻量探活
（`driver.current_package`）。一旦发现会话失效，会自动重建 Appium 会话并把重建次数
记录到报告里，避免一条用例把后面几十条全部拖红。

---

## 十一、实测验证情况

以下用例已在 **NEO N6 PRO / Android 16 (SDK 36) / 720x1600 / 中文系统**
上用 `--smoke`（单循环）实跑通过：

| 用例 | 名称 | 结果 |
|---|---|---|
| Stability_01 | 联系人（新建 → 校验 → 删除 → 校验） | ✅ 通过 |
| Stability_08 | 相机/拍照（前后置各 3 张） | ✅ 通过 |
| Stability_10 | 相机/摄像（录制 → 回放 → 删除） | ✅ 通过 |
| Stability_11 | 图库（进相册 → 打开图片 → 滑动浏览） | ✅ 通过 |
| Stability_12 | 图库照片删除（删 5 张） | ✅ 通过 |
| Stability_26 | 地图（搜索 → 选择 → 滑动） | ✅ 通过 |
| Stability_27 | wifi 连接 | ✅ 通过 |
| Stability_28 | 蓝牙 wifi 开关 | ✅ 通过 |
| Stability_30 | 文件管家（复制到新文件夹） | ✅ 通过 |
| Stability_31 | 日历（新建多个 → 查看 → 删除） | ✅ 通过 |
| Stability_32 | 时钟（新建 → 删除闹钟） | ✅ 通过 |
| Stability_33 | 录音机（录音 → 播放 → 删除） | ✅ 通过 |
| Stability_34 | 主题（壁纸和风格） | ✅ 通过 |
| Stability_36 | 应用切换（按原顺序从最近任务切回） | ✅ 通过 |

**环境跳过**（脚本执行正常，但本机不具备条件，报告里显示 SKIPPED 并带原因）：

| 用例 | 原因 |
|---|---|
| Stability_35 | 本机最近任务界面没有【全部清除】按钮，系统不支持一键清理 |

**按配置默认跳过**（依赖 SIM 卡或账号登录）：
Stability_02 / 03 / 04 / 09 / 24 / 25 / 29。

其余用例（视频 13/14、音乐 15/17、浏览器 18/19）
代码已按本机 dump 到的真实控件实现，未做长时间回归，
首次使用建议先 `--smoke` 逐条确认定位。

> 说明：不同厂商 ROM 的控件 id / 文案差异较大，
> 工程把这类差异全部收敛到 `locators.py` 与 `config.APPS`，
> 换机型时按第八节的方法补候选即可，不需要改用例逻辑。

---

## 十二、两个配套小工具

```bash
# 按用例文档的"预置条件"配置设备（灭屏/时间/保持唤醒/预置客服联系人）
python tools/prepare_device.py --check      # 先看当前状态
python tools/prepare_device.py              # 执行配置

# 清理被打断时残留的测试数据（联系人 / 日程 / 文件）
python tools/cleanup_test_data.py --check
python tools/cleanup_test_data.py
```

