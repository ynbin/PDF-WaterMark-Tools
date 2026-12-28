#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.20.0 归档元数据更新：schedule-plan.json 版本字段+手动触发对象；run-log.json 第 8 条 manual_run。
runs / completed_triggers / planned_runs 保持 7 不变（手动升级不计入定时触发）。"""
import json
import pathlib

ROOT = pathlib.Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版')
TRIGGERED_AT = '2026-12-06T14:22:24+08:00'   # 补丁前基线 before-v120.html mtime 补录
COMPLETED_AT = '2026-12-06T15:13:47+08:00'  # Windows F 盘 15/15 ALL_MATCH 完成时刻
VERSION = 'v1.20.0'

# ---------- schedule-plan.json ----------
sp_path = ROOT / 'schedule-plan.json'
sp = json.loads(sp_path.read_text(encoding='utf-8'))
sp['current_version'] = VERSION
sp['latest_version'] = VERSION
sp['last_manual_run_at'] = COMPLETED_AT
sp['last_manual_run_version'] = VERSION
# completed_triggers / last_completed_trigger_number / planned_runs 保持 7 不变
sp['manual_permissions_refactor_upgrade'] = {
    'version': VERSION,
    'triggered_at': TRIGGERED_AT,
    'completed_at': COMPLETED_AT,
    'reason': '用户在 v1.19.0 交付后回复“同意”，经澄清选择“启动 v1.20.0 全量”：源代码深度重构 + permissions 模式详情文案统一 + 加密库权限位映射评估。采用方案 A（行为等价小步收敛重构）：抽取 buildEncryptionOptions 统一加密三分支、encryptionStatusKey 统一详情四态并新增 permissions 专用文案、加密常量/注释收敛；加密库权限位经 /P 矩阵复核正确（0x40/0x80 为保留位，表单为 bit9），不改第三方库。',
    'scheduled_triggers_unchanged': True,
    'completed_triggers': 7,
    'note': '手动升级，不创建/修改定时任务；7 次定时触发已在 v1.15.0 收官。triggered_at 因 trajectory 未存用户消息墙钟，以最早可核验工作文件（补丁前基线 before-v120.html，mtime 2026-12-06 14:22:24 +08:00）补录；completed_at 取 F 盘备份 15/15 ALL_MATCH 完成时刻。',
}
sp_path.write_text(json.dumps(sp, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('[OK] schedule-plan.json ->', sp['current_version'], 'completed_triggers=', sp['completed_triggers'],
      'last_completed=', sp['last_completed_trigger_number'])

# ---------- run-log.json ----------
rl_path = ROOT / 'upgrade-versions/run-log.json'
rl = json.loads(rl_path.read_text(encoding='utf-8'))
manifest = json.loads(pathlib.Path('/tmp/v120-build/backup-manifest-v120.json').read_text(encoding='utf-8'))

backup_files = [{'path': f['path'], 'bytes': f['bytes'], 'sha256': f['sha256']} for f in manifest['files']]
backup_sha = {f['path']: f['sha256'] for f in manifest['files']}

entry = {
    'triggered_at': TRIGGERED_AT,
    'completed_at': COMPLETED_AT,
    'version': VERSION,
    'title': '加密权限模型收敛重构与 permissions 详情文案修正',
    'status': 'completed',
    'test_result': 'pass',
    'version_dir': 'upgrade-versions/versions/v1.20.0',
    'trigger_type': 'manual_permissions_refactor_upgrade',
    'note': (
        '用户在 v1.19.0 交付后回复“同意”，经 interaction.ask 澄清选择“启动 v1.20.0 全量”。'
        '方案 A（小步收敛型重构，行为不变）：R1 抽取 buildEncryptionOptions(security) 统一 open-password/random/permissions '
        '三分支的 algorithm、8 个权限字段与 owner 注入，新增 SECURITY_ALGORITHM/READ_ONLY_PERMISSIONS 常量，applyPdfEncryption '
        '仅做库检查+调用，产物 /P 与 v1.19 逐位等价；R2 抽取 encryptionStatusKey(item) 统一未加密/random/permissions/open 四态，'
        '新增 zh/en detail.encryptedPermissions，修正 permissions 模式（空 user、无打开密码）此前误显“已加密（AES-256 打开密码）”；'
        'R3 加密模块常量/注释收敛（不改内联第三方库）；R5 触碰行缩进对齐；版本号 4 处运行值更新。'
        '加密库权限位映射评估（C 项）：内联库 buildPermissions 基础掩码 0xFFFFF000|0xC0 置位保留位 bit7/8 与 bit13-32，'
        '8 个 allow* 正确映射 bit3 打印/bit4 修改/bit5 复制/bit6 批注/bit9 表单/bit10 提取/bit11 组装/bit12 高清打印；'
        '纠正 v1.19 报告“0x40/0x80 为强制 fill-forms/accessibility、后 4 常量偏移 2”的旧措辞——0x40/0x80 是 PDF 保留位，表单为 bit9=0x100；'
        '产品层 allowExtraction 跟随 allowCopying、allowHighQualityPrint 跟随 allowPrinting 为 UI 简化绑定，非漏配；库与产品均无 bug，不改库。'
        '专项 E2E 41/41（permissions 三组 /P 矩阵：仅打印 0xfffff8c4、全选 0xfffffffc、全不勾 0xfffff0c0；空 user decrypt=1、owner=2、错误=0；'
        'AES-256 V5/R6/L256；详情三态；localStorage 无密码；零外链；无 pageerror），v1.19 专项回归 38/38、v1.16 主回归 34/34、'
        '边界负向 4/4、冒烟通过（版本断言更新为 v1.20.0），14 个内联脚本块 node --check 全过，测试输出无密码明文。'
        'bindEvents/onParamChange 拆分、el/state 模块化、pwa 构建链顺延 v1.21（建议先建 Git+单元测试）；permissions 详情权限明细弹窗、'
        'extraction/highQuality UI 解耦因改变交互契约列为非目标。手动升级，不计入 7 次定时触发，completed_triggers 保持 7，runs 不追加。'
        '触发时间说明：本会话 trajectory 未持久化用户消息墙钟时间，triggered_at 以本版本最早可核验工作文件（补丁前基线 before-v120.html，'
        'mtime 2026-12-06 14:22:24 +08:00）补录；completed_at 取 F 盘备份 15/15 ALL_MATCH 完成时刻。'
    ),
    'local_backup': {
        'version': VERSION,
        'attempted_at': COMPLETED_AT,
        'completed_at': COMPLETED_AT,
        'env_name': 'MYREMOTEPC',
        'target_path': r'F:\我的小程序\pdf-watermark-tool',
        'status': 'success',
        'reason': (
            '云端归档后切换本地 Windows（PowerShell 7.6.4），按 backup-manifest-v120.json 清单经 Invoke-WebRequest 下载 15 个文件'
            '（根目录版本化 HTML 与全角 README，其余 13 个入 v1.20.0-reports 并保留 evidence/regression 子目录），'
            '用 Get-FileHash -Algorithm SHA256 与字节数同云端清单逐项比对一致（15/15 OK）；'
            '校验报告见 v1.20.0-reports/windows-backup-hashes-v120.txt，清单副本留存 v1.20.0-reports/backup-manifest-v120.json。'
        ),
        'files': backup_files,
        'sha256': backup_sha,
    },
}

assert not any(r.get('version') == VERSION and r.get('trigger_type') == 'manual_permissions_refactor_upgrade'
               for r in rl['manual_runs']), 'v1.20 manual_run 已存在，禁止重复追加'
rl['manual_runs'].append(entry)
rl['current_version'] = VERSION
# runs / completed_triggers / planned_runs 保持不变（手动升级不追加 runs、不计入定时触发）
rl_path.write_text(json.dumps(rl, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('[OK] run-log.json -> current_version=', rl['current_version'],
      'manual_runs=', len(rl['manual_runs']), 'runs=', len(rl['runs']),
      'completed_triggers=', rl['completed_triggers'], 'planned_runs=', rl['planned_runs'])
print('[OK] local_backup files=', len(backup_files), 'status=', entry['local_backup']['status'])
