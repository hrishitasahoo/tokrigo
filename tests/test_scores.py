import scores


def test_empty_database_has_no_scores(tmp_path):
    assert scores.top_scores(tmp_path / "s.db") == []


def test_top_scores_are_sorted_and_limited(tmp_path):
    db = tmp_path / "s.db"
    for value in (50, 10, 90, 30, 70, 20, 60):
        scores.save_score(db, value, 5, 1)
    top = scores.top_scores(db, 5)
    assert [row[0] for row in top] == [90, 70, 60, 50, 30]


def test_saved_row_keeps_all_fields(tmp_path):
    db = tmp_path / "s.db"
    scores.save_score(db, 120, 9, 3)
    assert scores.top_scores(db) == [(120, 9, 3)]


def test_scores_survive_reopening(tmp_path):
    db = tmp_path / "s.db"
    scores.save_score(db, 40, 2, 0)
    scores.init_db(db)
    assert scores.top_scores(db) == [(40, 2, 0)]
