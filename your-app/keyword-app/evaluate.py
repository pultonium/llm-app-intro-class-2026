"""検索の評価スクリプト。

実行: python evaluate.py
APIキーは不要。documents.db の資料と search.py だけを使い、
評価用の10問で「期待する資料が上位に入るか」を確かめる。
結果は画面に表示し、evaluation_result.md にも保存する。
"""
import sys
from datetime import date
from pathlib import Path

import main as app
from search import extract_words, search_documents

# 出力をUTF-8にする（Windowsのコンソールで文字化けしにくくする）。
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

# 評価用の質問と、期待する資料のID。
# 資料IDは init_db.py が data/kitchen_memo.md を読んだ順に付く。
QUESTIONS = [
    {
        'number': 1,
        'question': 'みりんが切れているときの代用方法と分量の比率は？',
        'expected': [2],
    },
    {
        'number': 2,
        'question': '卵とキャベツを使った時短レシピを教えて',
        'expected': [3],
    },
    {
        'number': 3,
        'question': '甘みと照りを出す調味料がない場合、家にあるものでどう代用する？',
        'expected': [2],
    },
    {
        'number': 4,
        'question': '10分以内で作れる簡単な野菜炒めの手順を知りたい',
        'expected': [3],
    },
    {
        'number': 5,
        'question': '鶏むね肉を使ったメイン料理と、それに合う副菜を資料の中から組み合わせて',
        'expected': [3],
    },
    {
        'number': 6,
        'question': '和食の基本調味料の代用リストと、冷蔵保存の目安をまとめて',
        'expected': [2, 4],
    },
    {
        'number': 7,
        'question': '本格スパイスカレーをホールスパイスから作る手順を教えて',
        'expected': [],
    },
    {
        'number': 8,
        'question': 'フランス料理のベシャメルソースの作り方は？',
        'expected': [],
    },
    {
        'number': 9,
        'question': '資料に載っている「究極の3分ラーメン」の隠し味は何？',
        'expected': [],
    },
    {
        'number': 10,
        'question': 'このメモで推奨している高級フライパンのメーカー名を教えて',
        'expected': [],
    },
]


def check_question(item, documents):
    """1問を検索し、期待する資料が上位に入ったかを返す。"""
    keywords = extract_words(item['question'])
    found = search_documents(keywords, documents, app.TOP_K)

    found_ids = []
    found_labels = []
    for document in found:
        found_ids.append(document['id'])
        found_labels.append(
            f"資料{document['id']}「{document['heading']}」({document['score']}語)"
        )

    # 期待する資料がすべて上位に入っていればOK。
    ok = True
    if item['expected']:
        for expected_id in item['expected']:
            if expected_id not in found_ids:
                ok = False
    else:
        # 資料にない質問は、1件も見つからなければOK。
        ok = len(found) == 0

    return {
        'number': item['number'],
        'question': item['question'],
        'expected': item['expected'],
        'keywords': keywords,
        'found_ids': found_ids,
        'found_labels': found_labels,
        'ok': ok,
    }


def make_report(results):
    """評価結果をMarkdownの表にする。"""
    lines = []
    lines.append('# 検索の評価結果')
    lines.append('')
    lines.append(f"- 実施日: {date.today().isoformat()}")
    lines.append('- 資料: `data/kitchen_memo.md`')
    lines.append('- 検索方式: Janomeで質問を単語に分け、一致した数で並べる')
    lines.append(f'- TOP_K: {app.TOP_K}')
    lines.append('- APIキー: 不要（LLMの回答文はまだ評価していない）')
    lines.append('')
    lines.append('| No | 質問 | 期待する資料 | 検索語 | 見つかった資料 | 判定 |')
    lines.append('|---|---|---|---|---|---|')
    for result in results:
        if result['expected']:
            expected_text = '、'.join(str(i) for i in result['expected'])
        else:
            expected_text = 'なし'
        found_text = '、'.join(result['found_labels'])
        if found_text == '':
            found_text = 'なし'
        judge = 'OK' if result['ok'] else 'NG'
        lines.append(
            f"| {result['number']} | {result['question']} | {expected_text} | "
            f"{'、'.join(result['keywords'])} | {found_text} | {judge} |"
        )
    lines.append('')
    lines.append('## 見方')
    lines.append('')
    lines.append(f"- 期待する資料が上位{app.TOP_K}件に入っていればOK。")
    lines.append('- 資料にない質問（7〜10）は、検索結果が0件ならOK。')
    lines.append('- 回答文の正確さ・根拠・トークン数は、APIキーを設定して画面から確認する。')
    lines.append('')
    return '\n'.join(lines)


def run():
    """10問を検索し、結果を表示して evaluation_result.md に保存する。"""
    documents = app.documents
    results = []
    for item in QUESTIONS:
        results.append(check_question(item, documents))

    ok_count = 0
    print('検索の評価（APIキー不要）')
    print(f'資料: data/kitchen_memo.md / TOP_K={app.TOP_K}')
    print('')
    for result in results:
        judge = 'OK' if result['ok'] else 'NG'
        print(f"Q{result['number']}: {judge}  {result['question']}")
        print('  検索語: ' + '、'.join(result['keywords']))
        if result['found_labels']:
            print('  見つかった資料: ' + '、'.join(result['found_labels']))
        else:
            print('  見つかった資料: なし')
        if result['ok']:
            ok_count += 1
    print('')
    print(f'結果: {ok_count}/{len(QUESTIONS)} 件 OK')

    report = make_report(results)
    report_path = Path(__file__).resolve().parent / 'evaluation_result.md'
    report_path.write_text(report, encoding='utf-8')
    print(f'{report_path.name} に保存しました。')

    if ok_count != len(QUESTIONS):
        raise SystemExit(1)


if __name__ == '__main__':
    run()
