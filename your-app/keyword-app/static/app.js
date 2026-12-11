// 画面の部品を、HTMLのidやclassで取り出しておく。
const form = document.getElementById('question-form');
const questionInput = document.getElementById('question');
const button = document.getElementById('send-button');
const statusText = document.getElementById('status');
const answerArea = document.getElementById('answer');
const keywordsArea = document.getElementById('keywords');
const sourcesList = document.getElementById('sources');
const registeredList = document.getElementById('registered-sources');
const registeredCount = document.getElementById('registered-count');
const exampleButtons = document.querySelectorAll('.example');

// 資料が見つからないときの、サーバー側の決まった断り方の先頭部分。
const REFUSAL_PREFIX = '手元のレシピメモには該当する情報がありません。';

// LLMに渡した資料を一覧で表示する。
function showSources(sources) {
  sourcesList.replaceChildren(); // 前回の表示を消す

  if (sources.length === 0) {
    const item = document.createElement('li');
    item.className = 'muted';
    item.textContent = '参照した資料はありません。';
    sourcesList.appendChild(item);
    return;
  }

  for (const source of sources) {
    const item = document.createElement('li');

    const title = document.createElement('strong');
    title.textContent = '[資料' + source.id + '] ' + source.title + ' / ' + source.heading;

    const body = document.createElement('p');
    body.textContent = source.body;

    const note = document.createElement('small');
    note.textContent = '原本: data/' + source.source + ' の' + source.slide + '枚目 / 一致した検索語の数: ' + source.score;

    item.appendChild(title);
    item.appendChild(body);
    item.appendChild(note);
    sourcesList.appendChild(item);
  }
}

// 登録されている資料の一覧を表示する。見出しを押すと本文が開く。
function showRegisteredSources(sources) {
  registeredList.replaceChildren();
  registeredCount.textContent = sources.length + '枚';

  if (sources.length === 0) {
    const item = document.createElement('li');
    item.className = 'muted';
    item.textContent = '登録されている資料はありません。';
    registeredList.appendChild(item);
    return;
  }

  for (const source of sources) {
    const item = document.createElement('li');
    const details = document.createElement('details');

    const summary = document.createElement('summary');
    summary.textContent = '[資料' + source.id + '] ' + source.heading;

    const meta = document.createElement('p');
    meta.className = 'source-meta';
    meta.textContent = '原本: data/' + source.source + ' の' + source.slide + '枚目';

    const body = document.createElement('p');
    body.className = 'source-body';
    body.textContent = source.body;

    details.appendChild(summary);
    details.appendChild(meta);
    details.appendChild(body);
    item.appendChild(details);
    registeredList.appendChild(item);
  }
}

// 起動時に /api/sources を読み、登録資料の一覧を出す。APIの料金はかからない。
async function loadRegisteredSources() {
  try {
    const response = await fetch('/api/sources');
    if (!response.ok) {
      throw new Error('登録資料を読み込めませんでした。');
    }
    const data = await response.json();
    showRegisteredSources(data.sources);
  } catch (error) {
    registeredList.replaceChildren();
    registeredCount.textContent = '-';
    const item = document.createElement('li');
    item.className = 'muted';
    item.textContent = '登録資料を読み込めませんでした。サーバーを再起動して試してください。';
    registeredList.appendChild(item);
  }
}

// 質問の例を押したら、質問欄に入れる。
function fillQuestion(event) {
  questionInput.value = event.currentTarget.dataset.question;
  questionInput.focus();
}

// 「質問する」ボタンを押したときの処理。
async function askQuestion(event) {
  event.preventDefault(); // フォーム送信でページが再読み込みされるのを止める

  const question = questionInput.value.trim();
  if (question === '') {
    statusText.textContent = '質問を入力してください。';
    return;
  }

  // 前回の結果を消し、ボタンを押せないようにする。
  button.disabled = true;
  statusText.textContent = 'レシピメモを調べています…';
  answerArea.textContent = '';
  answerArea.classList.remove('refusal');
  keywordsArea.textContent = '-';
  showSources([]);

  try {
    // サーバーに質問を送る。
    const response = await fetch('/api/ask', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({question: question})
    });

    let data = {};
    try {
      data = await response.json();
    } catch (error) {
      data = {};
    }

    if (!response.ok) {
      // サーバーが返したエラーの説明を表示する。
      let message = '入力内容を確認してください。';
      if (typeof data.detail === 'string') {
        message = data.detail;
      }
      throw new Error(message);
    }

    // textContentを使い、LLMの出力をHTMLとして実行しない。
    answerArea.textContent = data.answer;
    const isRefusal = typeof data.answer === 'string' && data.answer.startsWith(REFUSAL_PREFIX);
    answerArea.classList.toggle('refusal', isRefusal);

    if (Array.isArray(data.keywords)) {
      keywordsArea.textContent = data.keywords.join('、');
    }

    const sources = Array.isArray(data.sources) ? data.sources : [];
    showSources(sources);

    if (sources.length === 0) {
      statusText.textContent = '該当する資料がないため、APIを呼ばずに回答を保留しました。';
    } else {
      statusText.textContent = '完了（入力' + data.input_tokens + 'トークン・出力' + data.output_tokens + 'トークン）';
    }
  } catch (error) {
    if (error instanceof TypeError) {
      // fetch自体が失敗したとき（サーバーが止まっている、通信できないなど）。
      statusText.textContent = '通信に失敗しました。サーバーが起動しているか確認してください。';
    } else {
      statusText.textContent = error.message;
    }
  } finally {
    button.disabled = false;
  }
}

for (const exampleButton of exampleButtons) {
  exampleButton.addEventListener('click', fillQuestion);
}
form.addEventListener('submit', askQuestion);
loadRegisteredSources();
