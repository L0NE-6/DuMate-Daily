# Changelog

All notable changes to DuMate Daily are documented in this file.

## [1.3.0] - 2026-12-29

### Changed

- 每日登录积分改为**双端签到**：PC 端（`console.bce.baidu.com`，`bce-sessionid` + `bce-user-info`）
  与网页/手机端（`dumate.baidu.com`，`BDUSS`）各自 `loginBonusInfo → loginBonus → loginBonusInfo`；
  Cookie 里只有一端凭据时只跑那一端，两端都有时分别检查。
- 所有签到请求补上 `dumate-version` 与 `X-Dumate-Client-Type: desktop`：官方活动自 2026-12-22
  起按客户端版本门禁，默认版本升到 `1.0.103`，可用 `DUMATE_CLIENT_VERSION` 覆盖。
- `loginBonusInfo` 新增解析 `signInDays`：含北京今天即视为今日已领（`hasIssued` 之外的第二证据）。
- 结果新增 `PARTIAL`（一端成功一端失败）与 `VERSION_BLOCKED`（`code=410105`，不再混成登录失效）。
- 页面要求验证码/人机验证时返回 `CAPTCHA_REQUIRED`，不当作登录失效。
- Cookie 校验放宽为 `bce-sessionid` 或 `BDUSS` 至少一个；新增 `DUMATE_WEB_BASE_URL`。

### Tests

- 新增双端签到、版本门禁头、`410105`、`signInDays`、部分失败、仅网页端凭据等 9 条回归；
  全量 59 个单测通过。

## [1.2.0] - 2026-12-18

### Added

- 充能计划任务分类：`DUAL_LOGIN` / `MOBILE_PUSH` / `DOWNLOAD_MOBILE_CHAT` / `INVITATION` /
  `FIRST_PRO_AUTO_RENEW` / `PRO_AUTO_RENEW` / `COFFEE2026` 直接跳过（需真实客户端/邀请/付费）
- `QUERY_INPUT`：先走模型网关真的提一次问（`X-Dumate-Ask-Scene: task`，`deepseek-v41-flash`，stream 读完即止），再 `task/complete`
- `task/complete` body 带 `source: "pc"`
- `task_id` 传数字（字符串返回 400 参数错误:TaskID）
- `QUERY_INPUT` 网关提问 403 时仍尝试 `task/complete`（实测服务端仍接受）
- `INVITED`（兑换好友邀请码）未兑换时跳过

## [1.1.0] - 2026-11-28

### Added

- 充能计划（growth plan）**并入 `dumate_daily.py`**，不新增独立脚本、不新增凭据：
  签到之后接着读活动状态、完成未完成任务、抽奖、领实物奖，全部写在同一条账号结果里。
- 接口取自官网前端 bundle：`activity/growth-plan/{page/status,tasks,task/complete,
  draw,draw/status,prize/claim}`，覆盖前端 `taskType` 全枚举。
- 任务分型：`query` / `suiteName` 与行为型、订阅型任务标记 `needs_evidence`，报告里
  明确「可能不通过」——服务端才是最终判定，脚本只提交 `task_id`。
- 写操作开关：`--no-booster`、`--booster-only`、`--booster-dry-run`、`--no-draw`、
  `--max-draw N`、`--contact`、`--task ID|NAME`。
- 风控显式失败：写操作走百度 acs+banti 签名，风控响应报 `RISK_BLOCKED`，不静默成功。
- 汇总新增 `booster` 段（完成任务数 / 失败任务数 / 抽奖次数）。

### Changed

- README（中文）与 5 份翻译（en / zh-Hant / ja / ko / pt-BR）同步补充充能计划章节、
  参数表与「能自动完成哪些任务」的判定口径。
- `pyproject.toml` 描述改为「daily login bonus + booster plan」。

### Tests

- 新增 `tests/test_dumate_booster.py`（任务解析、dry-run 零写入、风控、`--task` 过滤、
  签到与充能合并执行）；全量 41 个单测通过。

## [1.0.0] - 2026-11-24

### Added

- Standalone Baidu DuMate daily login-bonus runner.
- Multi-account Cookie parsing with isolated requests sessions.
- Strict `loginBonusInfo -> loginBonus -> loginBonusInfo` readback.
- Positive `totalPoints` delta requirement before reporting a new claim.
- Distinction between already claimed, newly claimed, not applied, and credit
  not confirmed.
- Desktop `auth.json` reader with AES-256-GCM decryption and domain filtering.
- Ignored local cookie-file workflow via `DUMATE_COOKIE_FILE`.
- Query mode, single-account selection, JSON Lines output, and aggregate report.
- PushPlus, Bark, WxPusher, ServerChan, WeCom, DingTalk, and generic webhook
  notifications.
- Windows, Linux, Qinglong, and GitHub Actions documentation.
- Chinese README, five translated guides, donation QR assets, and tests.
