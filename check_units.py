from app import app, db, Unit

with app.app_context():
    units = Unit.query.all()
    if not units:
        print("No units found in the database.")
    else:
        print(f"Found {len(units)} units:")
        for unit in units:
            print(f"ID: {unit.id}, Title: '{unit.title}', Description: '{unit.description}'")
            print(f"  Number of lessons: {len(unit.lessons)}")
            outcomes = set()
            for lesson in unit.lessons:
                if lesson.learning_outcome:
                    outcomes.add(lesson.learning_outcome.title)
            print(f"  Number of unique outcomes: {len(outcomes)}")
            print(f"  Outcomes: {outcomes}")
            print("-" * 20)
