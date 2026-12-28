#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.21.0 归档元数据更新：schedule-plan.json 版本字段+手动触发对象；run-log.json 第 9 条 manual_run。
runs / completed_triggers / planned_runs 保持 7 不变（手动升级不计入定时触发）。
注意：v1.21 backup-manifest 的文件字段为 dst（正斜杠），写入 run-log 时转换为 Windows 反斜杠路径，与历史条目一致。"""
import json
import pathlib

ROOT = pathlib.Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版')
TRIGGERED_AT = '2026-12-06T15:00:57+08:00'   # 补丁前基线 before-v121.html mtime 补录
COMPLETED_AT = '2026-12-06T16:14:46+08:00'  # Windows F 盘 23/23 ALL_MATCH 完成时刻
ATTEMPTED_AT = '2026-12-06T16:13:34+08:00'  # backup-manifest-v121.json 生成时刻（切 Windows 下载前）
VERSION = 'v1.21.0'
TRIGGER_TYPE = 'manual_default_random_hint_upgrade'

# ---------- schedule-plan.json ----------
sp_path = ROOT / 'schedule-plan.json'
sp = json.loads(sp_path.read_text(encoding='utf-8'))
sp['current_version'] = VERSION
sp['latest_version'] = VERSION
sp['last_manual_run_at'] = COMPLETED_AT
sp['last_manual_run_version'] = VERSION
# completed_triggers / last_completed_trigger_number / planned_runs 保持 7 不变
assert 'manual_default_random_hint_upgrade' not in sp, 'schedule-plan 已存在 v1.21 手动对象，禁止重复'
sp['manual_default_random_hint_upgrade'] = {
    'version': VERSION,
    'triggered_at': TRIGGERED_AT,
    'completed_at': COMPLETED_AT,
    'reason': '用户要求“PDF加密方式默认为第四个选项（每文件随机权限密码 random）”。经 interaction.ask 两题澄清：①仅移动默认选中（最小改动+必要文案/测试适配，不做无关重构）；②random 批次生成完成后强提示导出（醒目引导立即复制/导出 CSV，不自动下载）。采用方案 A（最小补丁+轻提示）：加密方式默认 selected 由 none 移到 random；zh/en 文案默认标记同步并新增生成后导出提示 security.randomExportHint；random 批次完成后显示醒目提示条 #randomExportHint，复用既有 CSV 导出管线、不自动下载。',
    'scheduled_triggers_unchanged': True,
    'completed_triggers': 7,
    'note': '手动升级，不创建/修改定时任务；7 次定时触发已在 v1.15.0 收官。triggered_at 因 trajectory 未存用户消息墙钟，以最早可核验工作文件（补丁前基线 before-v121.html，mtime 2026-12-06 15:00:57 +08:00）补录；completed_at 取 F 盘备份 23/23 ALL_MATCH 完成时刻。',
}
sp_path.write_text(json.dumps(sp, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('[OK] schedule-plan.json ->', sp['current_version'], 'completed_triggers=', sp['completed_triggers'],
      'last_completed=', sp['last_completed_trigger_number'])

# ---------- run-log.json ----------
rl_path = ROOT / 'upgrade-versions/run-log.json'
rl = json.loads(rl_path.read_text(encoding='utf-8'))
manifest = json.loads(pathlib.Path('/tmp/v121-build/backup-manifest-v121.json').read_text(encoding='utf-8'))

# v1.21 manifest 用 dst（正斜杠）；run-log 历史条目用 Windows 反斜杠 path
backup_files = [{'path': f['dst'].replace('/', '\\'), 'bytes': f['bytes'], 'sha256': f['sha256']}
               for f in manifest['files']]
backup_sha = {f['dst'].replace('/', '\\'): f['sha256'] for f in manifest['files']}

entry = {
    'triggered_at': TRIGGERED_AT,
    'completed_at': COMPLETED_AT,
    'version': VERSION,
    'title': '加密方式默认改为每文件随机权限密码并增加生成后导出强提示',
    'status': 'completed',
    'test_result': 'pass',
    'version_dir': 'upgrade-versions/versions/v1.21.0',
    'trigger_type': TRIGGER_TYPE,
    'note': (
        '用户要求“PDF加密方式默认为第四个选项（每文件随机权限密码 random）”。经 interaction.ask 两题澄清：'
        '①仅移动默认选中（最小改动+必要文案/测试适配，不做无关重构）；②random 批次生成完成后强提示导出'
        '（醒目引导立即复制/导出 CSV，不自动下载）。方案 A（最小补丁+轻提示，选定）：P01 option selected 移动'
        '（none 去 selected、random 加 selected）；P02 zh/en 6 条 i18n（modeNone/modeRandom 默认标记 + 新增 security.randomExportHint）；'
        'P03 DOM 新增 #randomExportHint；P04 el 缓存；P05 updateRandomPwLink 提示块（n>0 && !state.running，tr 填充 {n}）；'
        'P06 版本号 4 处运行值更新。加密模式无 localStorage 持久化（仅 HTML/el 缓存/collect/validate/update/init 引用），'
        '改 HTML selected 即对所有新打开生效；initSecurityFields→updateSecurityFields 初始正确显示 #randomPwField。'
        '专项 E2E 17/17（首次加载默认 random、random 字段可见、none 未选中、默认生成加密且空密码 decrypt(\'\')=1、'
        '生成期不自动下载、完成提示含数量与导出引导、导出按钮 blob 启用、CSV 表头/行数、切 none 隐藏字段、零外链无 pageerror）；'
        'v1.20 专项回归 41/41、v1.19 专项 38/38、v1.16 主回归 34/34、边界负向 4/4、冒烟 SMOKE_TEST_PASSED；'
        '14 个内联脚本块 node --check 全过、零外部请求；测试输出无密码明文。'
        '回归适配（仅 /tmp 副本，不改历史归档）：v1.16 夹具在 run 前显式 select_option 选 none（原“默认不加密”用例）；'
        'smoke 副本版本断言更新为 v1.21.0、主流程与 cancel 流程 run 前显式选 none，并将协作式取消注入延迟 300ms→1200ms '
        '以消除当前云主机环境时序竞态（经 v1.20 基线 before-v121.html 对照复现相同最终态，确认非本版本回归，产品取消逻辑未改）。'
        '范围控制：未做 bindEvents/onParamChange 拆分等顺延重构；不自动下载密码 CSV（用户明确选择“强提示”而非自动导出）。'
        '手动升级，不计入 7 次定时触发，completed_triggers 保持 7，runs 不追加。'
        '触发时间说明：本会话 trajectory 未持久化用户消息墙钟时间，triggered_at 以本版本最早可核验工作文件'
        '（补丁前基线 before-v121.html，mtime 2026-12-06 15:00:57 +08:00）补录；completed_at 取 F 盘备份 23/23 ALL_MATCH 完成时刻。'
    ),
    'local_backup': {
        'version': VERSION,
        'attempted_at': ATTEMPTED_AT,
        'completed_at': COMPLETED_AT,
        'env_name': 'MYREMOTEPC',
        'target_path': r'F:\我的小程序\pdf-watermark-tool',
        'status': 'success',
        'reason': (
            '云端归档后切换本地 Windows（PowerShell 7.6.4），按 backup-manifest-v121.json 清单经 Invoke-WebRequest 下载 23 个文件'
            '（根目录版本化 HTML 与全角 README，其余 21 个入 v1.21.0-reports 并保留 evidence/regression 子目录），'
            '用 Get-FileHash -Algorithm SHA256 与字节数同云端清单逐项比对一致（23/23 OK）；'
            '校验报告见 v1.21.0-reports/windows-backup-hashes-v121.txt，清单副本留存 v1.21.0-reports/backup-manifest-v121.json。'
        ),
        'files': backup_files,
        'sha256': backup_sha,
    },
}

assert not any(r.get('version') == VERSION and r.get('trigger_type') == TRIGGER_TYPE
               for r in rl['manual_runs']), 'v1.21 manual_run 已存在，禁止重复追加'
rl['manual_runs'].append(entry)
rl['current_version'] = VERSION
# runs / completed_triggers / planned_runs 保持不变（手动升级不追加 runs、不计入定时触发）
rl_path.write_text(json.dumps(rl, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('[OK] run-log.json -> current_version=', rl['current_version'],
      'manual_runs=', len(rl['manual_runs']), 'runs=', len(rl['runs']),
      'completed_triggers=', rl['completed_triggers'], 'planned_runs=', rl['planned_runs'])
print('[OK] local_backup files=', len(backup_files), 'status=', entry['local_backup']['status'])
