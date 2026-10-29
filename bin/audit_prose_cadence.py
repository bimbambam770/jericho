#!/usr/bin/env python3
"""
Diagnostic tool for Prose Cadence, Burstiness, and Anti-Uncanny-Valley markers.
Analyzes Hebrew story markdown files for:
- Gary Provost rhythm: sentence length variance and burstiness (StDev/Mean).
- Uniform sentence chains (>=3 consecutive sentences of similar length).
- Short sentence punch ratio (<=5 words) vs sweeping multi-clause sentences (>=25 words).
- Filter verbs (e.g. ראתה, הרגיש).
- Formulaic closures.
"""

import glob
import os
import re
import statistics
import sys

FILTER_VERBS = [
    r'(?:^|[^\u0590-\u05fe])(?:[והשכ]?רא[תהו]|הביט[הו]?|הרגיש[הו]?|שמע[הו]?)(?:[^\u0590-\u05fe]|$)'
]

CLOSURE_WORDS = [
    r'(?:^|[^\u0590-\u05fe])(לסיכום|בסופו של דבר|וכך עמדו|בסיכומו של)(?:[^\u0590-\u05fe]|$)'
]

def split_sentences(text):
    clean = re.sub(r'[\”\“\«\»\"]', '', text)
    # Split by period, exclamation, question mark, or colon followed by space/newline
    raw = [s.strip() for s in re.split(r'[\.\!\?]+', clean) if s.strip()]
    return raw

def analyze_chapter(filepath, verbose=False):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    lines = content.splitlines()
    paras = [p.strip() for p in content.split('\n\n') if p.strip() and not p.startswith('#')]

    all_sentences = []
    all_lengths = []
    uniform_chains = []
    filter_verb_matches = []

    for p_idx, p in enumerate(paras, 1):
        sentences = split_sentences(p)
        s_lens = [len(s.split()) for s in sentences]
        all_sentences.extend(sentences)
        all_lengths.extend(s_lens)

        # Check for filter verbs
        for fv in FILTER_VERBS:
            m = re.findall(fv, p)
            if m:
                filter_verb_matches.append((p_idx, m))

        # Check for uniform chains (3+ consecutive sentences of similar length)
        for i in range(len(s_lens) - 2):
            l1, l2, l3 = s_lens[i], s_lens[i+1], s_lens[i+2]
            if abs(l1 - l2) <= 3 and abs(l2 - l3) <= 3 and l1 >= 8:
                uniform_chains.append({
                    'para_idx': p_idx,
                    'sent_indices': (i+1, i+2, i+3),
                    'lengths': (l1, l2, l3),
                    'text_sample': ' / '.join(sentences[i:i+3])
                })

    mean_len = statistics.mean(all_lengths) if all_lengths else 0
    stdev_len = statistics.stdev(all_lengths) if len(all_lengths) > 1 else 0
    burstiness = (stdev_len / mean_len) if mean_len > 0 else 0

    short_count = sum(1 for l in all_lengths if l <= 5)
    medium_count = sum(1 for l in all_lengths if 6 <= l <= 24)
    long_count = sum(1 for l in all_lengths if l >= 25)
    total_s = len(all_lengths) if all_lengths else 1

    short_pct = (short_count / total_s) * 100
    med_pct = (medium_count / total_s) * 100
    long_pct = (long_count / total_s) * 100

    # Ending analysis
    last_para = paras[-1] if paras else ""
    ending_closure_flags = []
    for cw in CLOSURE_WORDS:
        m = re.findall(cw, last_para)
        if m:
            ending_closure_flags.append(m)

    result = {
        'filepath': filepath,
        'filename': os.path.basename(filepath),
        'paras': len(paras),
        'sentences': total_s,
        'mean': mean_len,
        'stdev': stdev_len,
        'burstiness': burstiness,
        'short_count': short_count,
        'short_pct': short_pct,
        'med_count': medium_count,
        'med_pct': med_pct,
        'long_count': long_count,
        'long_pct': long_pct,
        'uniform_chains': uniform_chains,
        'filter_verbs_count': len(filter_verb_matches),
        'ending_closure_flags': ending_closure_flags,
    }

    if verbose:
        print(f"\n=======================================================")
        print(f" Cadence Analysis: {result['filename']}")
        print(f"=======================================================")
        print(f"Paragraphs: {result['paras']} | Sentences: {result['sentences']}")
        print(f"Mean Length: {mean_len:.1f} words | StDev: {stdev_len:.1f} | Burstiness: {burstiness:.2f}")
        print(f"Short (<=5w): {short_count} ({short_pct:.1f}%) | Med (6-24w): {medium_count} ({med_pct:.1f}%) | Long (>=25w): {long_count} ({long_pct:.1f}%)")
        print(f"Uniform Chains (Monotony Traps): {len(uniform_chains)}")
        for uc in uniform_chains:
            print(f"  * Para {uc['para_idx']} [Lens: {uc['lengths']}]: {uc['text_sample'][:120]}...")
        if ending_closure_flags:
            print(f"  [!] Potential formulaic closure found in ending: {ending_closure_flags}")
        print(f"=======================================================\n")

    return result

def main():
    if len(sys.argv) > 1 and sys.argv[1] != '--summary':
        target = sys.argv[1]
        if os.path.isfile(target):
            analyze_chapter(target, verbose=True)
            return

    files = sorted(glob.glob(os.path.join(os.path.dirname(__file__), '..', 'story', '*.md')))
    print(f"{'Chapter':<28} | {'Sentences':<9} | {'Mean':<5} | {'StDev':<5} | {'Burst':<5} | {'Short %':<7} | {'Long %':<7} | {'Chains':<6}")
    print("-" * 88)
    for f in files:
        res = analyze_chapter(f, verbose=False)
        print(f"{res['filename']:<28} | {res['sentences']:^9} | {res['mean']:4.1f} | {res['stdev']:4.1f} | {res['burstiness']:4.2f} | {res['short_pct']:5.1f}% | {res['long_pct']:5.1f}% | {len(res['uniform_chains']):^6}")

if __name__ == '__main__':
    main()
