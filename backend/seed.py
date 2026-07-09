from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.memory import Memory
from app.models.user import User
from app.services.auth_service import hash_password


def run() -> None:
    db = SessionLocal()
    try:
        existing_user = db.scalar(select(User).where(User.username == "demo@example.com"))
        if existing_user is None:
            existing_user = User(
                username="demo@example.com",
                password_hash=hash_password("demo"),
                nickname="Kai",
            )
            db.add(existing_user)
            db.flush()
        else:
            # Always re-hash demo password to ensure bcrypt (migration from old SHA-256)
            existing_user.password_hash = hash_password("demo")
            db.flush()

        seed_memories = [
            ("profile", "软件工程专业学生", 5),
            ("preference", "喜欢讨论技术问题", 4),
            ("issue", "长期面临项目压力", 5),
            ("experience", "曾参加 AI 竞赛，当时情绪焦虑", 3),
            ("pattern", "经常在深夜讨论学业压力", 4),
        ]

        for memory_type, content, importance in seed_memories:
            exists = db.scalar(
                select(Memory).where(
                    Memory.user_id == existing_user.id,
                    Memory.type == memory_type,
                    Memory.content == content,
                    Memory.is_deleted.is_(False),
                )
            )
            if exists is None:
                db.add(
                    Memory(
                        user_id=existing_user.id,
                        type=memory_type,
                        content=content,
                        importance=importance,
                    )
                )

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    run()
    print("Seed data inserted.")
