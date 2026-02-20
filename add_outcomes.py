from app import app, db, LearningOutcome, Lesson, Unit

with app.app_context():
    # Find the unit - try both names
    unit = Unit.query.filter_by(title='وحدة التركيبات الكهربية').first()
    if not unit:
        unit = Unit.query.filter_by(title='وحدة تمديد وتوصيل أنظمة الطاقة الشمسية').first()
        if unit:
            # Update title if it's the old one
            unit.title = 'وحدة التركيبات الكهربية'
            unit.description = 'تركيب وصيانة الأنظمة الكهربية'
            db.session.commit()
            print("Updated unit title")

    if unit:
        print(f"Found unit: {unit.title}")
        
        new_outcomes = [
            {"code": "4", "title": "إجراءات السلامة والصحة المهنية", "description": "تطبيق قواعد السلامة والصحة المهنية في أعمال التركيبات الكهربية"},
            {"code": "5", "title": "أجهزة القياس الكهربية", "description": "استخدام أجهزة القياس الكهربية بدقة وكفاءة"},
            {"code": "6", "title": "تحديد الأعطال وإصلاحها", "description": "تشخيص الأعطال في الدوائر الكهربية وإصلاحها"},
            {"code": "7", "title": "ترشيد استهلاك الطاقة", "description": "تطبيق معايير كفاءة الطاقة وترشيد الاستهلاك"}
        ]
        
        for data in new_outcomes:
            outcome = LearningOutcome.query.filter_by(code=data['code']).first()
            if not outcome:
                outcome = LearningOutcome(
                    code=data['code'],
                    title=data['title'],
                    description=data['description']
                )
                db.session.add(outcome)
                db.session.commit()
                print(f"Created outcome {outcome.code}")
            else:
                print(f"Outcome {outcome.code} already exists")
            
            # Check if linked to unit via lesson
            linked_lesson = Lesson.query.filter_by(learning_outcome_id=outcome.id, unit_id=unit.id).first()
            if not linked_lesson:
                lesson = Lesson(
                    title=f"مقدمة في {data['title']}",
                    content=f"<h2>{data['title']}</h2><p>درس تمهيدي عن {data['title']}</p>",
                    learning_outcome_id=outcome.id,
                    unit_id=unit.id,
                    order=10 + int(data['code']) # Order after existing lessons
                )
                db.session.add(lesson)
                db.session.commit()
                print(f"Created lesson for outcome {outcome.code}")
            else:
                print(f"Lesson for outcome {outcome.code} already exists")
        
        print("Done adding outcomes")
    else:
        print("Unit not found!")
