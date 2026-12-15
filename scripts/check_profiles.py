
print("Starting database profile check...")

try:
    from app.database import SessionLocal
    from app.models import AccessibilityProfile

    print("Imports successful.")

    with SessionLocal() as db:
        print("Database session created.")

        profiles = db.query(AccessibilityProfile).all()

        print("Total profiles found:", len(profiles))

        for profile in profiles:
            print("-------------------------")
            print("Profile ID:", profile.id)
            print("User ID:", profile.user_id)
            print("Profile Name:", profile.profile_name)
            print("Active:", profile.is_active)

    print("Database check completed.")

except Exception as error:
    print("ERROR:", repr(error))
