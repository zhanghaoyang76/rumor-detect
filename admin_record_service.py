from database import Record


def delete_records_by_ids(session, record_ids: list[int]) -> int:
    unique_ids = list(dict.fromkeys(record_ids))
    if not unique_ids:
        return 0
    records = session.query(Record).filter(Record.id.in_(unique_ids)).all()
    for record in records:
        session.delete(record)
    return len(records)
