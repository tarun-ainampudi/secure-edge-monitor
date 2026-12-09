from pathlib import Path
from sqlalchemy import create_engine, select, func, update, delete
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.exc import IntegrityError
from sqlalchemy import (
    Column,
    String,
    JSON,
    BOOLEAN,
    DATETIME,
)

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "edge_monitor.db"

DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
)

Base = declarative_base()


class EventRecord(Base):
    __tablename__ = "events"
    event_id = Column(String, primary_key=True)
    timestamp = Column(DATETIME(timezone=True), nullable=False)
    device_id = Column(String, nullable=False, index=True)
    subsystem = Column(String, nullable=False)
    severity = Column(String, nullable=False, index=True)
    metrics = Column(JSON, nullable=False)
    raw_message = Column(String, nullable=False)
    is_acknowledged = Column(BOOLEAN, nullable=False, default=False, index=True)
    acknowledged_at = Column(DATETIME(timezone=True), nullable=True)
    ack_notes = Column(String, nullable=True)


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    # Only required for creation of Tables
    Base.metadata.create_all(bind=engine)


def insert_event(event):
    db_event = EventRecord(**event.model_dump())

    try:
        with SessionLocal.begin() as session:
            session.add(db_event)
            session.flush()
        return True

    except IntegrityError:
        print("[Info] Duplicate or invalid event insertion")
        return False

    except Exception as e:
        print(f"[Error] Inserting event: {e}")
        return False


def get_event(event_id):
    try:
        with SessionLocal.begin() as session:
            query = select(EventRecord).where(EventRecord.event_id == event_id)
            return session.execute(query).all()
    except Exception as e:
        print(f"[Error] Getting particular event: {e}")
        return []


def delete_event(event_id):
    try:
        with SessionLocal.begin() as session:
            query = delete(EventRecord).where(EventRecord.event_id == event_id)
            return session.execute(query).rowcount
    except Exception as e:
        print(f"[Error] Deleting event: {e}")
        return 0


def update_event_ack(event_id, notes):
    try:
        with SessionLocal.begin() as session:
            query = (
                update(EventRecord)
                .where(EventRecord.event_id == event_id)
                .values(
                    is_acknowledged=True,
                    ack_notes=notes,
                    acknowledged_at=func.current_timestamp(),
                )
            )
            return session.execute(query).rowcount
    except Exception as e:
        print(f"[Error] Updating event ack: {e}")
        return 0


def get_latest_events():
    sub_query = (
        select(
            EventRecord,
            func.row_number()
            .over(
                partition_by=EventRecord.device_id,
                order_by=EventRecord.timestamp.desc(),
            )
            .label("row_num"),
        )
        .where(EventRecord.is_acknowledged.is_(False))
        .subquery()
    )

    query = select(sub_query).where(sub_query.c.row_num <= 10)

    try:
        with SessionLocal.begin() as session:
            return session.execute(query).all()
    except Exception as e:
        print(f"[Error] Getting latest events: {e}")
        return []


def get_stats():
    severity_query = select(EventRecord.severity, func.count().label("count")).group_by(
        EventRecord.severity
    )
    ack_query = select(
        EventRecord.is_acknowledged, func.count().label("count")
    ).group_by(EventRecord.is_acknowledged)

    stats = {"severity": {}, "acknowledgement": {}}

    try:
        with SessionLocal.begin() as session:
            severities = session.execute(severity_query).all()
            acks = session.execute(ack_query).all()

            for s in severities:
                stats["severity"][s.severity] = s.count

            for a in acks:
                stats["acknowledgement"][a.is_acknowledged] = a.count

            return stats

    except Exception as e:
        print(f"[Error] Getting stats: {e}")
        return stats


def get_events(limit=20, offset=0, device_id=None, severity=None, acknowledged=None):
    query = select(EventRecord).order_by(EventRecord.timestamp.desc())
    if device_id:
        query = query.where(EventRecord.device_id == device_id)
    if severity:
        query = query.where(EventRecord.severity == severity)
    if acknowledged is not None:
        query = query.where(EventRecord.is_acknowledged.is_(acknowledged))
    query = query.limit(limit).offset(offset)

    try:
        with SessionLocal.begin() as session:
            return session.execute(query).all()
    except Exception as e:
        print(f"[Error] Getting events: {e}")
        return []


def to_dict(row):
    """Convert a SQLAlchemy row (ORM entity or plain columns) to a dict."""
    first = row[0]
    if isinstance(first, EventRecord):
        return {c.name: getattr(first, c.name) for c in EventRecord.__table__.columns}
    return dict(row._mapping)


def get_recent_errors(limit=20):
    try:
        with SessionLocal.begin() as session:
            query = (
                select(EventRecord)
                .where(EventRecord.severity.in_(("ERROR", "CRITICAL")))
                .order_by(EventRecord.timestamp.desc())
                .limit(limit)
            )
            result = session.execute(query).all()
            if len(result) > 0:
                return f"Recent Errors: {[to_dict(row) for row in result]}"
            else:
                return f"No recent errors found"
    except Exception as e:
        print(f"[Error] Getting recent errors: {e}")
        return "Can't get recent errors at the moment"


def get_device_summary(device_id=None):
    if not device_id:
        return f"Latest events from all devices: {[to_dict(row) for row in get_latest_events()]}"
    try:
        with SessionLocal.begin() as session:
            query = (
                select(EventRecord.severity, func.count().label("count"))
                .where(EventRecord.device_id == device_id)
                .group_by(EventRecord.severity)
            )
            result = session.execute(query).all()
            if len(result) > 0:
                return f"{device_id} summary: {[to_dict(row) for row in result]}"
            else:
                return f"No records found for {device_id}"
    except Exception as e:
        print(f"[Error] Getting device summary: {e}")
        return f"Can't get {device_id} summary at the moment"


def search_telemetry_logs(
    limit=5, offset=0, device_id=None, severity=None, acknowledged=None
):
    result = get_events(limit, offset, device_id, severity, acknowledged)
    if len(result) > 0:
        return f"Specified Logs: {[to_dict(row) for row in result]}"
    else:
        return f"No records found with specified parameters"


def get_system_stats():
    return str(get_stats())
