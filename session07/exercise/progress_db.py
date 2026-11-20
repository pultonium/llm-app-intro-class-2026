def get_tasks(database, status):
    """database のDBから進捗を読み出す。

    status が 'all' なら全件、'todo' なら未完了だけ、'done' なら完了だけを返す。
    返す値の例: [{'id': 4, 'task': 'Janomeでキーワード検索を作る', 'done': False}]
    """
    # 実行するSQLは、この3つの決まった文だけ。LLMが作った文字列をSQLに入れない。
    if status == 'all':
        sql = 'SELECT id, task, done FROM tasks ORDER BY id'
    elif status == 'todo':
        sql = 'SELECT id, task, done FROM tasks WHERE done = 0 ORDER BY id'
    elif status == 'done':
        sql = 'SELECT id, task, done FROM tasks WHERE done = 1 ORDER BY id'
    else:
        raise ValueError('status は all・todo・done のどれかにしてください。')

    conn = sqlite3.connect(database)
    cursor = conn.cursor()
    cursor.execute(sql)
    rows = cursor.fetchall()
    conn.close()

    tasks = []
    for row in rows:
        # DBの1/0を、True/Falseに直して返す。
        tasks.append({'id': row[0], 'task': row[1], 'done': row[2] == 1})
    return tasks