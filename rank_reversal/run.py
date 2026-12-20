"""Verify the archive or replay Free and its supporting analyses in a temporary copy."""
import argparse, hashlib, os, sys, subprocess, time, tempfile, shutil, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify():
    manifest=ROOT/'SHA256SUMS'
    if not manifest.is_file():
        raise SystemExit('Missing rank_reversal/SHA256SUMS. Restore the archive before replay.')
    entries = manifest.read_text(encoding='utf-8').splitlines()
    if not entries:
        raise SystemExit('Empty rank_reversal/SHA256SUMS. Restore the archive before replay.')
    seen=set()
    for line in entries:
        expected, path = line.split('  ', 1)
        if path in seen or Path(path).is_absolute() or '..' in Path(path).parts:
            raise SystemExit(f'Invalid archive entry: {path}')
        seen.add(path)
        if not (ROOT / path).is_file() or digest(ROOT / path) != expected:
            raise SystemExit(f'Archive mismatch in {path}')
    required = {'audit/fragmentation.csv', 'plots/selection.tex', 'plots/selection.pdf',
                'audit/trace291.json', 'results/fixed_72.csv', 'example_291/certificate.json',
                'audit/measure_fixed.csv', 'framework_src/flow.json', 'plots/framework.pdf'}
    if required - seen:
        raise SystemExit(f'Missing inventory entries: {sorted(required - seen)}')
    print(f'Verified {len(entries)} archive files')
def run():
    if not __debug__:raise SystemExit('Please enable Python assertions.')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--verify-only',action='store_true',help='Check the file inventory without running the searches')
    ap.add_argument('--workers',type=int,default=3)
    ap.add_argument('--smoke',action='store_true')
    ap.add_argument('--path',action='store_true',help='Rebuild and check the exchange path thresholds and summary alone')
    ap.add_argument('--bounds',action='store_true',help='Rebuild the single-checkpoint LP profiles and group comparisons alone')
    ap.add_argument('--core' ,action='store_true',help='Run the Free study without the supplementary historical comparisons')
    opts=ap.parse_args()
    if opts.workers < 1:
        ap.error('--workers must be positive')
    if opts.verify_only:
        if any((opts.path, opts.bounds, opts.smoke, opts.core)):
            ap.error('--verify-only cannot be combined with a replay')
        verify()
        return
    if (opts.bounds or opts.path) and (opts.smoke or opts.core or (opts.bounds and opts.path)):
        ap.error('--path and --bounds are separate runs')
    os.environ['LP_WORKERS']=str(opts.workers)
    verify();start=time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)/'study'
        shutil.copytree(ROOT,folder,ignore=shutil.ignore_patterns('__pycache__','.git','*.so','.venv*'))
        workers=['--workers',str(opts.workers)]
        flag=['--smoke'] if opts.smoke else []
        def call(name,*args,report=None):
            print('Running',name,*args,flush=True)
            res=subprocess.run([sys.executable,'-B',name,*args],cwd=folder,check=True,stdout=subprocess.PIPE if report else None)
            if report:(folder/report).write_bytes(res.stdout)
        def same(*files):
            for f in files:
                p=folder/f;r=ROOT/f
                if f.endswith('.json'):equal=json.loads(p.read_text())==json.loads(r.read_text())
                else:equal=p.read_text()==r.read_text()
                assert equal, f'Regenerated values differ in {f}'
            print('Checked',len(files),'files',flush=True)
        def bounds():
            call('lp/test_quota.py')
            call('experiments/check_tails_misses.py')
            if not opts.smoke:
                call('lp/boundaries.py')
                same('lp/breaks.csv')
                call('lp/check.py')
            call('lp/summary.py')
            same('lp/switches.csv','lp/summary.csv')
            call('lp/tables.py')
            same('tables/joint_bounds.tex','tables/choices_full.tex')
        def path_profile():
            call('examples/verify.py')
            call('experiments/check_path_index.py')
            call('experiments/check_half.py')
            if not opts.smoke:
                call('experiments/test_path_gap.py')
                (folder/'results/path_caps.csv').unlink()
                call('experiments/path_caps.py',*workers)
                same('results/path_caps.csv')
            summary=('results/path_summary.csv','tables/path.tex')
            for name in summary:(folder/name).unlink()
            call('experiments/path_summary.py')
            same(*summary)
            call('experiments/check_combined.py')
            cert = 'examples/Satsuma_1.352.json'
            (folder/cert).unlink()
            call('verify_switch.py','--export',cert)
            same(cert)
            windows=('results/decision_rates.csv','results/decision_windows.csv')
            for name in windows:(folder/name).unlink()
            call('experiments/decision_windows.py')
            same(*windows)
        if opts.path:
            path_profile()
            print('PASS path',round(time.monotonic()-start,1),'s')
            return
        if opts.bounds:
            bounds()
            print('PASS bounds',round(time.monotonic()-start,1),'s')
            return
        # Check the published panels before the replay overwrites temporary results.
        print('Checking the ten figures and the Tails profile', flush=True)
        subprocess.run(['bash', 'check_figures.sh'], cwd=folder, check=True,
                       env={**os.environ, 'PYTHON': sys.executable})
        call('experiments/profiles.py')
        call('experiments/check_domain.py')
        call('experiments/check_tails_profile.py')
        if opts.smoke:call('experiments/check_satsuma.py')
        call('experiments/check_frontier.py')
        if not opts.smoke:
            call('experiments/domain.py')
            call('experiments/frozen.py',*workers)
            call('experiments/faces.py')
            call('experiments/frontier.py',*workers)
            call('experiments/heldout_exact.py',*workers)
            call('experiments/summary7.py')
            call('experiments/check_examples.py',*workers)
            call('experiments/costs.py')
            call('experiments/matched.py',*workers)
            same('results/matched.csv')
            call('experiments/measure.py')
            same('results/caps.csv','results/boundary_checks.csv','results/costs.csv')
            same('results/domains.csv','results/faces.csv','results/bands.csv','results/frozen_pairs.csv',
                 'results/frozen_triples.csv','results/frozen_blocks.csv','results/frozen_witnesses.jsonl',
                 'results/heldout_exact.csv','results/heldout_witnesses.jsonl','results/heldout_filtered.jsonl',
                 'tables/later.tex','tables/bands.tex','results/coverage.csv')
        call('experiments/check_sharp.py')
        call('experiments/count_separation.py')
        if not opts.smoke:
            call('experiments/intervals.py',*workers)
            call('experiments/sides.py')
            same('results/sides.csv')
            call('experiments/four_audit.py')
            same('results/intervals.csv','results/interval_sites.csv','results/interval_blocks.csv',
                 'results/interval_witnesses.jsonl','results/four_audit.csv')
        call('experiments/test_reuse.py')
        call('experiments/sweep_gap.py')
        call('experiments/test_theory.py')
        call('experiments/test_window.py')
        call('experiments/test_checkpoint.py')
        call('experiments/test_tails_gap.py')
        call('experiments/separate_verify.py')
        call('experiments/count_sweep.py')
        call('experiments/cloud_correction.py',report='results/cloud_correction.json')
        same('results/cloud_correction.json')
        call('experiments/check_background.py',report='results/background.json')
        same('results/background.json')
        call('par2/par2_exact.py','--root','.','--out','par2/results',*workers,*flag)
        call('par2/check_witnesses.py','--root','.','--results','par2/results',*flag)
        if not opts.smoke:
            same(*['par2/results/'+p for p in ['pairs.csv','summary.json','witnesses.jsonl']])
            call('par2/continuous.py',*workers)
            call('par2/checkpoints.py')
            call('par2/case_curve.py')
            same('par2/results/continuous.jsonl','results/checkpoints.csv','results/case_curve.csv')
            call('experiments/window_round.py',*workers)
            call('paper_data.py')
            call('sharing_example.py')
            call('experiments/check_last_record.py',*workers)
            same('results/last_record.csv')
            call('experiments/tails.py','--csv','results/tails.csv')
            call('experiments/overlap.py')
            call('experiments/construct.py',*workers)
            call('experiments/check_counts.py')
            call('experiments/check_intervals.py')
            same('tables/intervals.tex','tables/spacing.tex')
            same('results/overlap.csv','results/construct.csv','results/construct.jsonl')
            call('experiments/coupled.py',*workers)
            same('results/tails.csv','results/coupled.csv')
            call('experiments/prefix_sweep.py',*workers)
            call('experiments/check_prefix.py')
            same('results/prefix_sweep.csv','results/prefix_witnesses.jsonl')
            call('par2/one_anchor.py',*workers)
            same('results/one_anchor.jsonl')
            call('experiments/compare.py')
            same('results/compare.csv','tables/reuse.tex')
            same('tables/sharing.tex','results/sharing_example.json')
            same('results/window_round.csv','results/paired.csv','results/comparisons.json','tables/allpairs.tex','tables/grid.tex','tables/joint.tex')
            call('experiments/tails_profile.py')
            call('experiments/tails_table.py')
            same('tables/tails.tex')
            call('experiments/check_satsuma.py')
            same('results/tails_costs.csv','results/tails_summary.csv','tables/choices.tex')
        call('experiments/check_list.py')
        call('verify_inset.py')
        call('numbers9.py')
        if not opts.smoke:
            call('excess.py')
        call('decision_table.py')
        same('tables/decision.tex')
        bounds()
        path_profile()
        if not opts.core:
            call('experiments/check_disclosure.py',*workers,*flag)
            if not opts.smoke:same(*['results/disclosure/'+x for x in ['capped_mixed.csv','par2_fixed.csv','solved.csv','summary.json']])
    print('PASS',('smoke' if opts.smoke else 'Free core' if opts.core else 'Free and supplementary comparisons'),round(time.monotonic()-start,1),'s')
if __name__=='__main__':run()
