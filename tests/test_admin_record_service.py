from database import Record
from admin_record_service import delete_records_by_ids


def test_delete_records_by_ids_deletes_only_selected_records(session_factory):
    with session_factory() as session:
        session.add_all([
            Record(content="记录一", is_rumor=1),
            Record(content="记录二", is_rumor=0),
            Record(content="记录三", is_rumor=1),
        ])
        session.flush()
        rows = session.query(Record).order_by(Record.id).all()

        deleted_count = delete_records_by_ids(
            session,
            [rows[0].id, rows[2].id, rows[2].id],
        )
        session.flush()

        remaining = session.query(Record).all()
        assert deleted_count == 2
        assert [row.content for row in remaining] == ["记录二"]


def test_delete_records_by_ids_ignores_missing_ids(session_factory):
    with session_factory() as session:
        session.add(Record(content="保留记录", is_rumor=0))
        session.flush()

        deleted_count = delete_records_by_ids(session, [999999])

        assert deleted_count == 0
        assert session.query(Record).count() == 1
