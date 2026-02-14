from app.core.security import get_password_hash
from app.db.base import Base
from app.db.session import engine, SessionLocal
from app.models.enums import RoleEnum
from app.models.user import User
from app.models.village import Village


def ensure_user(db, *, email, full_name, role, village_id=None):
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        return existing
    user = User(
        email=email,
        full_name=full_name,
        role=role,
        village_id=village_id,
        password_hash=get_password_hash("ChangeMe123!"),
        is_active=True,
    )
    db.add(user)
    return user


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        tunis = db.query(Village).filter(Village.name == "SOS Tunis").first()
        if not tunis:
            tunis = Village(name="SOS Tunis", zone="Nord")
            db.add(tunis)
            db.flush()

        sfax = db.query(Village).filter(Village.name == "SOS Sfax").first()
        if not sfax:
            sfax = Village(name="SOS Sfax", zone="Sud")
            db.add(sfax)
            db.flush()

        ensure_user(db, email="admin.it@sos.local", full_name="Admin IT", role=RoleEnum.ADMIN_IT)
        ensure_user(db, email="national@sos.local", full_name="Directeur National", role=RoleEnum.NATIONAL)
        ensure_user(
            db,
            email="director.tunis@sos.local",
            full_name="Directeur Village Tunis",
            role=RoleEnum.DIRECTEUR_VILLAGE,
            village_id=tunis.id,
        )
        ensure_user(
            db,
            email="safe.tunis@sos.local",
            full_name="Safeguarding Tunis",
            role=RoleEnum.SAFEGUARDING,
            village_id=tunis.id,
        )
        ensure_user(
            db,
            email="psy.tunis@sos.local",
            full_name="Psychologue Tunis",
            role=RoleEnum.PSYCHOLOGUE,
            village_id=tunis.id,
        )
        ensure_user(
            db,
            email="social.tunis@sos.local",
            full_name="Responsable Social Tunis",
            role=RoleEnum.RESPONSABLE_SOCIAL,
            village_id=tunis.id,
        )
        ensure_user(
            db,
            email="declarant.tunis@sos.local",
            full_name="Declarant Terrain Tunis",
            role=RoleEnum.DECLARANT,
            village_id=tunis.id,
        )

        db.commit()
        print("Seed done. Default password for all users: ChangeMe123!")
    finally:
        db.close()


if __name__ == "__main__":
    main()
