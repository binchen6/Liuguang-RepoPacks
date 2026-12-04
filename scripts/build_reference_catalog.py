#!/usr/bin/env python3
"""Build one independent, credential-free adaptation pack per reference repository."""
import argparse, collections, copy, hashlib, json, pathlib, zipfile
from urllib.parse import urlsplit

ALIASES = {
    'csp_DoubanCAT': 'csp_Douban', 'csp_BiliCAT': 'csp_Bili', 'csp_HBBiliYSCAT': 'csp_Bili',
    'csp_MoggCAT': 'csp_Mogg', 'csp_WoggCAT': 'csp_Wogg', 'csp_HBAppQiCAT': 'csp_AppQi',
    'csp_HBgetappCAT': 'csp_AppGet', 'csp_ChangZhangCAT': 'csp_Czsapp', 'csp_Xb6vCAT': 'csp_Xb6v',
    'csp_KanqiuCAT': 'csp_Kanqiu', 'csp_PushCAT': 'csp_Push', 'csp_HB360CAT': 'csp_Kan360',
}
REPOS = {'肥猫': ('feimao', 'http://肥猫.net/'), '摸鱼': ('moyu', 'http://www.y456y.com/'),
         '潇洒': ('xiaosa', 'https://9877.kstore.space/sun.json'), '小虎斑': ('xiaohuban', 'http://hb.小虎斑.site:25252/仅供测试/')}

def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def identity(site):
    value = [site.get('api', '').strip().lower(), int(site.get('type', 3)), site.get('ext'), site.get('header')]
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canonical.encode()).hexdigest()

def build_zip(directory, dist, version):
    target = dist / f'{directory.name}-v{version}.zip'
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for file in sorted(directory.rglob('*')):
            if not file.is_file():
                continue
            info = zipfile.ZipInfo(file.relative_to(directory).as_posix(), (2026, 12, 3, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, file.read_bytes())
    return target

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--references', type=pathlib.Path, required=True)
    parser.add_argument('--inventory', type=pathlib.Path, required=True)
    parser.add_argument('--version', default='1.0.0')
    parser.add_argument('--release-tag', default='reference-repositories-v1.0.0')
    args = parser.parse_args()
    repo = pathlib.Path(__file__).resolve().parent.parent
    dist = repo / 'dist'
    dist.mkdir(exist_ok=True)
    inventory = json.loads(args.inventory.read_text(encoding='utf-8-sig'))
    lookup = {(site['repository'], site['Key']): site for site in inventory}
    manifest = json.loads((repo / 'manifest.json').read_text(encoding='utf-8-sig'))
    legacy = json.loads((repo / 'packs/y456y/pack.json').read_text(encoding='utf-8-sig'))
    entries, coverage = [], []
    counts = collections.Counter()
    for label, (slug, origin) in REPOS.items():
        with zipfile.ZipFile(args.references / label / '本地包.zip') as archive:
            config = json.loads(archive.read('config.json').decode('utf-8-sig'))
        pack_id = slug + '-desktop'
        rules, extensions, assets = [], [], {}
        fingerprint = lookup[(label, config['sites'][0]['key'])]['fingerprint']
        signature = sorted({site['key'].strip().lower() + '\t' + (site.get('api', '').strip().lower() if site.get('api', '').startswith('csp_') else 'script-or-http') for site in config['sites']})
        for site in config['sites']:
            inv, api = lookup[(label, site['key'])], site.get('api', '')
            match = {'key': site['key']}
            if api.startswith('csp_'):
                match['api'] = api
            fallback = {**match, 'kind': 'info', 'title': site['name'], 'message': '新版适配需升级客户端；旧客户端继续沿用自身已有实现。'}
            old = next((rule for rule in legacy['sites'] if label == '摸鱼' and rule.get('api', '').lower() == api.lower() and (not rule.get('key') or rule['key'] == site['key'])), None)
            extension, status = None, 'restricted'
            reason = '尚无经验证的桌面协议或可移植实现；仅提供状态说明，未确认播放。'
            if old:
                fallback = {**copy.deepcopy(old), **match}
                status, reason = 'legacy-rule', '保留既有摸鱼站点规则；本次未重新确认在线播放。'
                if fallback['kind'] == 'js':
                    script = fallback['scriptFile']
                    assets[script] = (repo / 'packs/y456y' / script).read_bytes()
            if inv['native']:
                status, reason = 'native', '客户端现有路由：' + inv['native'] + '；接口状态另见实测记录。'
            elif inv['js'] or inv['python']:
                status, reason = 'script', '使用原仓库脚本及客户端通用运行时；不重新分发 JAR 或账号参数。'
            elif api in ALIASES:
                status, reason = 'alias', '仓库类名映射到 ' + ALIASES[api] + '；保留当前仓库 ext 与会话，尚需逐站实播。'
                extension = {**match, 'kind': 'alias', 'aliasApi': ALIASES[api], 'requires': ['pack-extensions-v1']}
                if ALIASES[api] in ('csp_AppQi', 'csp_AppGet'):
                    extension['requires'].append('android-app-v1')
                    extension['overrideUniversal'] = True
                    extension['verification'] = 'protocol'
            elif inv['genericHtml']:
                status, reason = 'generic-discovery', '交由客户端通用 CMS/HTML 发现；未逐站确认首页和播放。'
            if fallback['kind'] == 'info':
                fallback['message'] = reason
            if extension is None and fallback['kind'] != 'info':
                extension = copy.deepcopy(fallback)
                extension['requires'] = ['pack-extensions-v1']
            if extension is not None:
                extension['requires'].append('rule-reuse-v1')
                extension['reuseIdentities'] = [identity(site)]
                extension['features'] = ['home', 'category', 'search', 'detail', 'play']
                extensions.append(extension)
            rules.append(fallback)
            coverage.append({'repository': label, 'key': site['key'], 'name': site['name'], 'api': api if api.startswith('csp_') else 'script-or-http', 'status': status, 'pack': pack_id, 'reason': reason})
            counts[status] += 1
        definition = {'id': pack_id, 'name': label + '仓库适配包', 'version': args.version,
                      'description': '按仓库独立导入；按仓库身份兼容备用网址，重复规则比较并复用。包含受限说明，不代表全站可播放。',
                      'restrictToRepository': True, 'matchHosts': [urlsplit(origin).hostname] if slug != 'xiaosa' else [],
                      'matchRepositoryUrls': [origin], 'repositoryFingerprints': [fingerprint], 'repositorySignature': signature, 'sites': rules}
        if extensions:
            definition['extensions'] = {'schemaVersion': 1, 'sites': extensions}
        folder = repo / 'packs' / pack_id
        folder.mkdir(exist_ok=True)
        dump(folder / 'pack.json', definition)
        (folder / 'README.md').write_text('# ' + definition['name'] + '\n\n' + definition['description'] + '\n\n参考入口：' + origin + '\n\n共 ' + str(len(rules)) + ' 项站点规则/说明；无须下载逐站包。仓库指纹与站点签名识别备用域名。复用须明确声明 rule-reuse-v1 且 API、类型、ext、header 的规范化摘要一致，避免将不同站点或协议参数混用。验证等级、功能覆盖及优先级决定相同站点的更优规则；说明卡不会覆盖可用实现。\n\nHBAppQi/HBgetapp 的 overrideUniversal 用于避免未识别的安卓类名被通用 HTML 接管；它们实际使用表单和 AES JSON 协议。离线协议、签名及真实 QiJi 样本的证据见 docs/extension-format.md；未声称所有映射已实播。\n\n旧客户端只读取 sites，忽略 extensions。公开 ZIP 不包含原 JAR、SO、ext 账号和私人密钥。逐站状态见仓库 docs/reference-site-coverage.json。\n', encoding='utf-8')
        for name, data in assets.items():
            target = folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        archive = build_zip(folder, dist, args.version)
        entries.append({'id': pack_id, 'name': definition['name'], 'version': args.version, 'description': definition['description'],
                        'matchHosts': definition['matchHosts'], 'repositoryFingerprints': [fingerprint], 'repositorySignature': signature, 'matchRepositoryUrls': [origin],
                        'downloadUrl': f'https://github.com/binchen6/Liuguang-RepoPacks/releases/download/{args.release_tag}/{archive.name}',
                        'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(), 'sizeBytes': archive.stat().st_size, 'siteCount': len(rules)})
    manifest['packs'] = [entry for entry in manifest['packs'] if entry['id'] == 'fantaitang'] + entries
    manifest['aliases'] = {'y456y': 'moyu-desktop'}
    manifest['updatedAt'] = '2026-12-04T02:00:00Z'
    dump(repo / 'manifest.json', manifest)
    (repo / 'docs').mkdir(exist_ok=True)
    dump(repo / 'docs/reference-site-coverage.json', coverage)
    print(json.dumps({'sites': len(coverage), 'newPacks': len(entries), 'status': counts}, ensure_ascii=False))

if __name__ == '__main__':
    main()
