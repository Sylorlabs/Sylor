#!/usr/bin/env python3
"""Field-type view: paired focused-compiler measurements with exact ELF and native oracles."""
import argparse, csv, hashlib, os, random, select, statistics, subprocess, time
from pathlib import Path

HEAD = 'b287e04fe118595f577f877fae29f70bb87a8133'
ROUTE = b'verified-ast-bridge\nast-subset\n'
ROUTES = {'no-field': b'zir-direct\n'}
EMPTY = 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
# Source SHA, original focused-driver ELF SHA, expected native exit and stdout SHA, size class.
CASES = {
 'parser': ('selfhost/parse_test.syl','c0c52e19b7b5ce6104e861d558ae6a25010bb70a31ea2657f1c62c8c1114d95b','f9c1eb7664d36a2aa7c448484b6242fd154d19a1358cd4d38ac4ce4388d828e5',0,'281ce7b32582a6c52a202a9cb00b2493b5eb42f91c048c5c2e2754e4be960735','primary'),
 'encoder': ('tests/aarch64_memory_offset_encoder.syl','11bbf453338b4ca4a955d2b5ba83beab491d061b618e8d19d79d48e38c6b8855','2b58ab20cd5f1e9e2bfc2188ccde5a30583c2e8397d830edefab4493d588ae34',0,EMPTY,'primary'),
 'optimizer-holdout': ('selfhost/native/aoptimize_test.syl','539b97f526494418c8582285631d3eff2d31312041eb8984797492ea35ca5ba7','c2930717e3c83fb65e1937ca6846d5380de55bb45cf6ad7047cafeb907f5f02d',0,'670313df8fe711609766bbe0e294c0b03ab10018370658663dc646e521c6aa26','holdout'),
 'repr-fallback': ('tests/fixtures/driver_layout_x86_arm.syl','aff4e2603750cc0c84fb286b5d906b8184b4bdedfe5312c472aa325d0354cc72','9b38be0e73855723f0ef2c3822aa0a061ad6a9b9b2d818d1a04dbc9e12e8b142',0,EMPTY,'small'),
 'aggregate-abi': ('tests/x86_aggregate_param_copy.syl','a5d4054072a3a739a4ba1463a7fc2d39b929663ccc8962475de0b3368f0109b4','26d86d477e5479236fe7e87b816544acf0f81ef79737bf0e59a29e2218d95748',42,EMPTY,'small'),
 'direct': ('../field_type_shadow/fixtures/direct.syl','d0b0bd002815f511456f5c7237a25f710c5b35f4e973b477c001ab5cdf2d88db','da8e9e55ef12d923cdaf020012a4bb07e70e0d8a04fa5a961750ea976f18335e',42,EMPTY,'small'),
 'excluded': ('../field_type_shadow/fixtures/excluded.syl','3291320d7afe3e09f3f558a712c1af6e50d84a3d1eaae64c3de772c134d3b6ed','5c53d529aa986a40fea9f04fe097d84c2bdc83065b6c9ab4f456e6a399cfc57e',42,EMPTY,'small'),
 'capture': ('../field_type_shadow/fixtures/capture.syl','f12e4c099e568b69ee3e0a0e6ba0ec16981a65a8a4fa8feca1eeda8d7def2e54','1dfdd460c9c8405ce58370ee0e6290f8f0b28a696d1adf0c1c99ff180e5d0e91',42,EMPTY,'small'),
 'interleaved': ('../field_type_memo/fixtures/interleaved.syl','3a231dbaf312c3c1405a9756298578096109583f1bb315fa9864334424e514e2','2bd5461407b8eb72e182fcab495b32cb7f22058103d443f1c09f7e836a98faa1',42,EMPTY,'small'),
 'pointer-32-arithmetic': ('../field_type_memo/fixtures/pointer-32-arithmetic.syl','27b29db49c62861259ac74d2b45503518bf62ee991ccde2e43ab67c79bbc99d9','157d77aa15c23409bcc9f3e1109d79f44543a8b122df6bc563ec312b62bb05e4',42,EMPTY,'small'),
 'value-32-arithmetic': ('../field_type_memo/fixtures/value-32-arithmetic.syl','501b7266a4ebbed003dcf4da049d409864c71173b7c228b786ee3023e9c02e82','bcedd7a96eb4a419a58d278a1026b756b63c3b6fc41f0ad17c7417a5c9f38b26',42,EMPTY,'small'),
 'bool-normalization': ('../field_type_shadow/fixtures/bool-normalization.syl','ad82349eb55f657f83b22654c2136507635ca1daf67f1d6977575a787f82fdef','7bff49875bec5d5c3bb081da509bb71ae3a50835117e787103b6e0615f2bd600',42,EMPTY,'parity'),
 'decl-owner': ('../field_type_shadow/fixtures/decl-owner.syl','68e5b551bd27c172911d8a6bb2f696c23d893375febe7ea7fcc09c50b4d86529','dfb1971c92782713775b24f8974bc2d345a9db23259b86f21cd5ee50e0789df8',42,EMPTY,'parity'),
 'generic-defer': ('../field_type_shadow/fixtures/generic-defer.syl','4cc0d088cb4122cb4d151351b1e848799d24c2db6cf3499150a2cccbdfed3cca','71aaa7a5b62df814f08cdb235bdbeca027c188f5fb404aa0b71b9d464d71cb45',42,EMPTY,'parity'),
 'generic-owner': ('../field_type_shadow/fixtures/generic-owner.syl','0b8197365c912c48bc9e1582f21d0e527171ede777807b7c6238facd7eef90e2','7b9ba4a99826fbf5c078a1d8b297cfa86aac3f67e82c106b49807a002f84e627',42,EMPTY,'parity'),
 'scope-narrow': ('../field_type_shadow/fixtures/scope-narrow.syl','a7d7eedf9c81d4cbf5a743d9649f183588d8536a2b868f17a59244fafec2d482','8e1cb0663e0d6094906b537eab08b4347c44efc4c52a2013e01905f01178db8a',42,EMPTY,'parity'),
 'scope-restore': ('../field_type_shadow/fixtures/scope-restore.syl','4cf33bbe271199ce6b0f27b7353a94c2212b6a0d991041bae2343c39c59e8722','e9e19fc1edc9fdf046081384187b1e58eed40e39c205b76b206d4063c265ec6a',42,EMPTY,'parity'),
 'generic-aggregate': ('./fixtures/generic-aggregate.syl','ff57acca3d8819d227bdaedb2fa1bf355233756cc9ba6134c5f01063ecab8968','1a6b2d5251fbd178a12ad004ae895ee8c5923020848c2da4ee1a96b547f2f9ef',42,EMPTY,'parity'),
 'repr-c-width': ('tests/fixtures/repr_c_xbutton_event.syl','fb80615098c00046b02f7d3d4276849fe0b790e22b8cf3a01ae2baf907f3fe7f','cdfa6dadeea38d42a462c61f4f7b89b31e84e7ceb119f467017b16ac13dc7223',42,EMPTY,'parity'),
 'no-field': ('./fixtures/no-field.syl','ab5c33fe59720a2fa50bff32e850fb451b63d9ddab9234c289c5ffafbd1c5dcd','8e6da49812d3d5fde99f9ca0e1dcfe64552563c71e93668d5f245724b03f015a',42,EMPTY,'small'),
 'shadow-slot': ('../field_type_shadow/fixtures/shadow-slot.syl','3da24c88909949df3ab95bde2835e7f13bdcb5d4f9845d1178e9c7f0e26b0668','f82d50dfe800ab7d87a6d9669221e0b5b6aa40c6153c4c3d42a44119a06b08b0',42,EMPTY,'parity'),
}


def sha(data): return hashlib.sha256(data).hexdigest()


def require(ok, problem):
    if not ok: raise RuntimeError(problem)


def invoke(driver, src, dest, mode, cwd, so, se, expected_route):
    dest.unlink(missing_ok=True)
    with so.open('wb') as outf, se.open('wb') as errf:
        t = time.perf_counter_ns()
        p = subprocess.Popen([driver, src, dest, mode], cwd=cwd,
                             stdin=subprocess.DEVNULL, stdout=outf, stderr=errf)
        fd = os.pidfd_open(p.pid)
        poll = select.poll()
        poll.register(fd, select.POLLIN)
        try:
            done = bool(poll.poll(60_000))
            if not done: p.kill()
            _, status, usage = os.wait4(p.pid, 0)
            elapsed = time.perf_counter_ns() - t
            p.returncode = os.waitstatus_to_exitcode(status)
        finally:
            os.close(fd)
    require(done and p.returncode == 0, (src, mode, 'timeout/exit', p.returncode, se.read_bytes()[:256]))
    route, errs = so.read_bytes(), se.read_bytes()
    require(route == expected_route and errs == b'', (src, mode, 'invalid route/diagnostics', route[:256], errs[:256]))
    blob = dest.read_bytes()
    require(blob.startswith(b'\x7fELF'), (src, mode, 'not ELF'))
    return blob, (elapsed, round(usage.ru_utime * 1e9),
                  round(usage.ru_stime * 1e9), usage.ru_maxrss)


def smoke(dest, cwd, status, stdout_sha):
    p = subprocess.run([dest], cwd=cwd, capture_output=True,
                       stdin=subprocess.DEVNULL, timeout=10)
    require(p.returncode == status and sha(p.stdout) == stdout_sha and not p.stderr,
            (dest, 'downstream', p.returncode, p.stdout[:256], p.stderr[:256]))
    return p.stdout


def upper(rows, col, seed):
    # Stratified by first mode. Descriptive paired group bootstrap, not a release guarantee.
    pools = [[p[col]/b[col] for first,b,p in rows if first == f] for f in ('base','view')]
    rng = random.Random(seed)
    samples = [statistics.median(sum([rng.choices(g,k=len(g)) for g in pools], [])) for _ in range(4000)]
    ratios = sum(pools, [])
    return statistics.median(ratios), sorted(samples)[3799], sum(x < 1 for x in ratios)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('driver', type=Path)
    p.add_argument('--root', type=Path, required=True, help='pristine b287e04 zag-poc directory')
    p.add_argument('--out', type=Path, required=True, help='new directory outside the checkout')
    p.add_argument('--case', choices=CASES, action='append')
    p.add_argument('--cpu', type=int, default=2)
    p.add_argument('--seed', type=int, default=1729)
    p.add_argument('--pairs', type=int, default=4)
    p.add_argument('--small-pairs', type=int, default=8)
    p.add_argument('--small-batch', type=int, default=8)
    p.add_argument('--check-only', action='store_true')
    a = p.parse_args()
    if any(n < 4 or n % 2 for n in (a.pairs,a.small_pairs)) or a.small_batch < 1:
        p.error('pair counts must be even and >=4; batch must be positive')
    driver, root, out = (x.resolve() for x in (a.driver,a.root,a.out))
    git = lambda *xs: subprocess.check_output(['git','-C',root,*xs], text=True).strip()
    gitroot = Path(git('rev-parse','--show-toplevel'))
    require(git('rev-parse','HEAD') == HEAD, 'wrong input source head')
    require(not git('status','--porcelain','--untracked-files=no'), 'dirty tracked input tree')
    require(not out.is_relative_to(gitroot) and not gitroot.is_relative_to(out), 'out must be separate from checkout')
    chosen = a.case or list(CASES)
    require(len(set(chosen)) == len(chosen), 'duplicate cases')
    os.sched_setaffinity(0, {a.cpu})
    out.mkdir(parents=True, exist_ok=False)
    names = ('wall_ns','userspace_ns','kernel_ns','peak_rss_kib','total_cpu_ns')
    dest, so, se = [out/x for x in ('program.elf','driver.stdout','driver.stderr')]
    (out/'manifest.txt').write_text(f'orig={HEAD}\ndriver_sha256={sha(driver.read_bytes())}\ncpu={a.cpu}\nseed={a.seed}\npairs={a.pairs}\nsmall_pairs={a.small_pairs}\nsmall_batch={a.small_batch}\ncases={",".join(chosen)}\n')
    def input_path(spec):
        if spec.startswith(("./", "../")):
            return (Path(__file__).resolve().parent / spec).resolve()
        return root / spec
    refs = {}
    for name in chosen:
        src, srcsha, elfsha, status, stdout, kind = CASES[name]
        require(sha(input_path(src).read_bytes()) == srcsha, (name, 'wrong fixture bytes'))
        base,_ = invoke(driver, input_path(src), dest, 'base', root, so, se, ROUTES.get(name, ROUTE))
        require(sha(base) == elfsha, (name, 'base differs from stock focused driver', sha(base)))
        check_base = smoke(dest, out, status, stdout)
        view,_ = invoke(driver, input_path(src), dest, 'view', root, so, se, ROUTES.get(name, ROUTE))
        require(view == base, (name, 'view ELF mismatch', sha(view)))
        require(smoke(dest, out, status, stdout) == check_base, (name, 'native stdout mismatch'))
        refs[name] = base
        print('preflight',name,elfsha,'native exit',status,'stdout',stdout,flush=True)
    # Exercise authority's effect-rejection path. Relative argv keeps diagnostic hashes stable.
    for path,srcsha,outsha in (
        ('tests/diag/e0002_realtime_alloc.syl','31598e0dcc8c90a3eabf2039eb86ae570893dd5ffeb0a7d27b39826c1a079882',
         '23dd373a49e509c7b15293a73b67fcc7d7fe229c615e892e1e35b45940246f34'),
        ('tests/diag/e0002_realtime_calls_io.syl','5204051ccc0fd37ab5da5d3a3b9712d5feed7d5a40d5671427fecc9afa30a26a',
         'c7acdd56be1512eb7eefc26616a4830f44670314c86000edea2cca87c2d550ad'),
    ):
        require(sha((root/path).read_bytes()) == srcsha,(path,'negative fixture drift'))
        for mode in ('base','view'):
            dest.unlink(missing_ok=True)
            q = subprocess.run([driver,path,dest,mode],cwd=root,capture_output=True,timeout=30)
            require(q.returncode == 3 and sha(q.stdout) == outsha and not q.stderr and not dest.exists(),
                    (path,mode,'changed effect rejection',q.returncode,q.stdout,q.stderr))
        print('rejected',path,'diagnostic',outsha,flush=True)
    if a.check_only: return
    rng = random.Random(a.seed)
    jobs = []
    for name in chosen:
        if CASES[name][-1] == 'parity': continue
        count = a.small_pairs if CASES[name][-1] == 'small' else a.pairs
        order = ['base','view'] * (count//2)
        rng.shuffle(order)
        jobs.extend((name,i,first) for i,first in enumerate(order))
    rng.shuffle(jobs)
    groups = {n:[] for n in chosen}
    with (out/'process.csv').open('w',newline='') as process, (out/'blocks.csv').open('w',newline='') as blocks:
        pw,bw = (csv.writer(f,lineterminator='\n') for f in (process,blocks))
        pw.writerow(('case','pair','first','mode','sample',*names,'elf_sha256','native_exit','native_stdout_sha256'))
        bw.writerow(('case','pair','first','mode','count',*names))
        for name,i,first in jobs:
            src, _, elfsha, status, stdout, kind = CASES[name]
            count = a.small_batch if kind == 'small' else 1
            group = {}
            for mode in (first,'base' if first == 'view' else 'view'):
                rows = []
                for j in range(count):
                    blob,m = invoke(driver, input_path(src), dest, mode, root, so, se, ROUTES.get(name, ROUTE))
                    require(blob == refs[name], (name, i, mode, j, 'ELF mismatch', sha(blob)))
                    rows.append((*m,m[1]+m[2]))
                smoke(dest, out, status, stdout)
                for j,m in enumerate(rows): pw.writerow((name,i,first,mode,j,*m,elfsha,status,stdout))
                group[mode] = tuple((max if c == 3 else sum)(m[c] for m in rows) for c in range(len(names)))
                bw.writerow((name,i,first,mode,count,*group[mode]))
            groups[name].append((first,group['base'],group['view']))
            process.flush(); blocks.flush()
            if kind != 'small':print('pair',name,i,first,group,flush=True)
    for name,rows in groups.items():
        if not rows: continue
        print('summary',name,len(rows),'paired blocks',flush=True)
        for c,metric in enumerate(names):
            med_b,med_p = [statistics.median(x[mode][c] for x in rows) for mode in (1,2)]
            if any(x[1][c] <= 0 for x in rows):
                print(metric,'medians',med_b,med_p,'undefined pair ratio'); continue
            med,upper95,wins = upper(rows,c,a.seed)
            print(metric,'medians',med_b,med_p,'paired ratio/upper95/wins',med,upper95,wins)
        print('strict observed upper95 wall <= 1.0:', upper(rows,0,a.seed)[1] <= 1.0)

if __name__ == '__main__': main()
