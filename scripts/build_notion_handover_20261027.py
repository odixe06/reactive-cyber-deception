"""Prepare compact, auditable Notion payloads; never publish or include credentials."""
import csv
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'results/logs/operation/notion_publication_20261027'
LINK = 'https://github.com/odixe06/reactive-cyber-deception/blob/main/'


def group_for(path):
    exp, name = path.relative_to(ROOT/'results/trial').parts[:2]
    changed = (exp=='exp1_tls' and name.startswith(('tcp_proxy', 'dataplane_proxy', 'vm_native'))
        or exp=='exp2' and name.startswith(('ack_during_clone', 'async_no_honeydata'))
        or exp=='exp3' and name.startswith(('fields_', 'typed_', 'entity_', 'residue_', 'wrappers_', 'qwen3_full', 'quality_eval'))
        or exp=='exp4' and name.startswith(('icmp_offload', 'reactive_icmp_cache')))
    return 'changed' if changed else 'unchanged'


def links(text, path):
    def convert(m):
        label, target = m.groups()
        if re.match(r'\w+://|#|mailto:', target): return m.group(0)
        try:
            p = (path/target.split('#')[0]).resolve().relative_to(ROOT)
        except ValueError: return m.group(0)
        return f'[{label}]({LINK}{p.as_posix()})'
    return re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', convert, text)


def previews(path):
    result = []
    names = {'rounds.csv', 'compare.csv', 'comparison.csv', 'paired_deltas.csv'}
    for p in sorted(path.rglob('*.csv')):
        if p.name not in names or any(x in p.parts for x in ['raw', 'source']): continue
        with p.open() as fh:
            reader = csv.DictReader(fh); rows = list(reader)
        if not rows: continue
        keys = [k for k in ['rep', 'run', 'mode', 'config', 'proto', 'n', 'lost', 'kpi2_ready_s',
            'kpi1_rss_mb_peak', 'd_rtt_ms', 'd_th_pct', 'ks_p_min', 'server_retrans', 'no_loss'] if k in rows[0]]
        if not keys: keys = list(rows[0])[:7]
        result.append(f'### `{p.relative_to(path)}` — {len(rows)} dòng\n\n'
            + '| '+' | '.join(keys)+' |\n| '+' | '.join(['---']*len(keys))+' |\n'
            + ''.join('| '+' | '.join(str(r.get(k, '')).replace('|', '\\|').replace('\n', ' ')[:100]
                for k in keys)+' |\n' for r in rows[:25])
            + ('\nPreview25dòng đầu theo thứtựfile; toàn bộ dòng/kểfail ởZIP.\n' if len(rows)>25 else ''))
        if len(result)==6: break
    return '\n\n'.join(result)


def package(path, key):
    files = sorted(p for p in path.rglob('*') if p.is_file() and not p.is_symlink())
    # Generation JSONL, PCAP, memory/VM/checkpoints/keys stay local; their locations are indexed.
    safe_ext = {'.md', '.py', '.sh', '.yaml', '.yml', '.json', '.csv', '.log', '.txt', '.toml', '.ini'}
    selected = [p for p in files if p.suffix in safe_ext and 'raw' not in p.relative_to(path).parts
        and 'generations' not in p.parts and '__pycache__' not in p.parts
        and not any(x in p.name.lower() for x in ['.env', 'credentials', 'api-token', '.key', '.pem'])]
    archive = OUT/'bundles'/(key+'.zip'); archive.parent.mkdir(parents=True, exist_ok=True)
    for size_cap in [2_000_000, 250_000, 60_000]:
        # Keep complete per-window KS evidence; the compressed bundle still has a hard size gate.
        chosen = [p for p in selected if p.stat().st_size<=size_cap
            or p.name in {'README.md', 'ks_tests.csv', 'window_tests.csv'}]
        index = io.StringIO(); writer = csv.writer(index)
        writer.writerow(['relative_path', 'bytes', 'included', 'sha256_if_included', 'storage'])
        included = set(chosen)
        for p in files:
            writer.writerow([str(p.relative_to(path)), p.stat().st_size, p in included,
                hashlib.sha256(p.read_bytes()).hexdigest() if p in included else '',
                'attached_zip' if p in included else 'local_artifact; see project manifests for checksum/restore'])
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for p in chosen: z.write(p, str(p.relative_to(path)))
            z.writestr('RAW_AND_FILES_INDEX.csv', index.getvalue())
            z.writestr('PACKAGE_SCOPE.txt', 'Compact evidence requested by user. Source root: '+str(path.relative_to(ROOT))
                +'\nRaw PCAP, generated corpora, VM/checkpoint/key files and oversized text are indexed, not uploaded. '
                'No .env or account credentials. Files may include snapshots predating later fixes; inspect source manifests.\n')
        if archive.stat().st_size<4_800_000: break
    assert archive.stat().st_size<4_800_000, archive
    return archive, len(chosen), len(files)-len(chosen)


def main():
    OUT.mkdir(parents=True, exist_ok=True); records = []
    for readme in sorted((ROOT/'results/trial').rglob('README.md')):
        path = readme.parent
        if path==ROOT/'results/trial' or 'resume1' in path.parts: continue  # operational-only drain history
        relative = path.relative_to(ROOT/'results/trial'); key = '__'.join(relative.parts)
        original = readme.read_text(); title = original.splitlines()[0].lstrip('# ').strip()
        title = relative.parts[0]+' · '+title[:160]
        group = group_for(path); archive, count, omitted = package(path, key)
        body = links('\n'.join(original.splitlines()[1:]).strip(), path)
        content = '## Phân loại và nguồn bằng chứng\n\n'
        content += ('Thay đổi pipeline: thêm khâu/cơ chế xử lý hoặc chuyển trạng thái.' if group=='changed'
            else 'Giữ pipeline trong phép so này: delta cấu hình/thực thi/tạo tải/đo lường; không thêm khâu nghiệp vụ.')
        content += '\n\nPhân loại theo **delta đang thử**; baseline có thể kế thừa relay/CRIU/renderer/cache ngoài paper. '
        content += 'Các lệch kế thừa và đối chứng nằm trong README; nhãn nhóm không xác nhận baseline giống hoàn toàn bài gốc.\n\n'
        content += f'Nguồn local: `{path.relative_to(ROOT)}`. [README có version]({LINK}{readme.relative_to(ROOT)}). '
        content += '[Paper gốc, DOI10.1016/j.comnet.2026.112203](https://doi.org/10.1016/j.comnet.2026.112203).\n\n'
        content += '## Kỹ thuật, tiêu chí, kết quả và bài học từ trial\n\n'+body
        preview = previews(path)
        if preview: content += '\n\n## Bảng từng lần chạy — đọc cùng tiêu chí trong README\n\n'+preview
        content += f'\n\n## File và giới hạn\n\nZIP đính kèm gồm {count} file hồ sơ; {omitted} file raw/lớn/không phù hợp upload được liệt kê trong `RAW_AND_FILES_INDEX.csv`. '
        content += 'Không có raw không đồng nghĩa zero loss hoặc test passed. Kết luận thiếu điều kiện/failed/NOT RUN giữ nguyên trong README. '
        content += 'Các biến thể cùng dataset không là network replicates độc lập; bảng CSV/JSON đính kèm giữ các lượt thất bại.\n'
        record = {'key': key, 'title': title, 'group': group, 'source': str(path.relative_to(ROOT)),
            'content': content, 'bundle': str(archive), 'bundle_sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
            'bytes': archive.stat().st_size, 'included_files': count, 'indexed_only': omitted}
        records.append(record)
    (OUT/'payloads.json').write_text(json.dumps(records, ensure_ascii=False, indent=2)+'\n')
    print('Prepared', len(records), 'pages; bundle bytes', sum(r['bytes'] for r in records),
          'groups', {g: sum(r['group']==g for r in records) for g in ['unchanged', 'changed']})


if __name__=='__main__': main()
