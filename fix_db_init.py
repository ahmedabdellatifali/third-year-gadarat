import os

file_path = r"c:\Users\Admin\Downloads\New folder (2)\برنامج_فني_تركيبات_كهربية\app.py"

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Split the content
# Part 1: Start to `def initialize_data():`
part1_end_idx = content.find("def initialize_data():")
part1 = content[:part1_end_idx]

# Part 2: The Routes start.
# Look for `# ==================== الصفحة الرئيسية وتسجيل الدخول ====================`
part2_start_marker = "# ==================== الصفحة الرئيسية وتسجيل الدخول ===================="
part2_start_idx = content.find(part2_start_marker)
part2 = content[part2_start_idx:]

# New initialize_data
new_init_data = """def initialize_data():
    \"\"\"تهيئة البيانات الأساسية\"\"\"
    
    # 1. إنشاء المعلم المقيم
    teacher = Teacher.query.filter_by(username='admin').first()
    if not teacher:
        teacher = Teacher(
            username='admin',
            password='admin123',
            name='المعلم المقيم'
        )
        db.session.add(teacher)
        db.session.commit()
    
    # 2. إنشاء الصفوف الدراسية
    grades_data = [
        {'grade_number': 1, 'name': 'الصف الأول'},
        {'grade_number': 2, 'name': 'الصف الثاني'},
        {'grade_number': 3, 'name': 'الصف الثالث'}
    ]
    
    for grade_data in grades_data:
        existing_grade = Grade.query.filter_by(grade_number=grade_data['grade_number']).first()
        if not existing_grade:
            grade = Grade(
                grade_number=grade_data['grade_number'],
                name=grade_data['name']
            )
            db.session.add(grade)
    
    db.session.commit()
    
    # 3. إنشاء الفصول الدراسية
    for grade in Grade.query.all():
        for sem_num in [1, 2]:
            existing_semester = Semester.query.filter_by(
                grade_id=grade.id,
                semester_number=sem_num
            ).first()
            if not existing_semester:
                semester = Semester(
                    grade_id=grade.id,
                    semester_number=sem_num,
                    academic_year='2025-2026'
                )
                db.session.add(semester)
    
    db.session.commit()

    # 4. مخرجات التعلم
    outcomes_data = [
        {"code": "1", "title": "تركيب أنظمة الطاقة الشمسية الغير متصلة بالشبكة", "description": "يتمكن الطالب من تركيب أنظمة الطاقة الشمسية الغير متصلة بالشبكة وفقاً للمعايير الفنية"},
        {"code": "2", "title": "تركيب أنظمة الطاقة الشمسية المتصلة بالشبكة", "description": "يتمكن الطالب من تركيب أنظمة الطاقة الشمسية المتصلة بالشبكة وفقاً للمعايير الفنية"},
        {"code": "3", "title": "صيانة أنظمة الطاقة الشمسية", "description": "يتمكن الطالب من صيانة أنظمة الطاقة الشمسية وفق معايير السلامة والصحة المهنية"}
    ]
    
    outcomes_map = {}
    for out_data in outcomes_data:
        outcome = LearningOutcome.query.filter_by(code=out_data['code']).first()
        if not outcome:
            outcome = LearningOutcome(
                code=out_data['code'],
                title=out_data['title'],
                description=out_data['description']
            )
            db.session.add(outcome)
            db.session.commit()
        outcomes_map[out_data['code']] = outcome

    # 5. إنشاء الوحدة (الصف الثالث - الفصل الثاني)
    grade3_sem2 = Semester.query.join(Grade).filter(
        Grade.grade_number == 3,
        Semester.semester_number == 2
    ).first()
    
    solar_unit = None
    if grade3_sem2:
        solar_unit = Unit.query.filter_by(
            semester_id=grade3_sem2.id,
            title='وحدة تمديد وتوصيل أنظمة الطاقة الشمسية'
        ).first()
        
        if not solar_unit:
            solar_unit = Unit(
                semester_id=grade3_sem2.id,
                title='وحدة تمديد وتوصيل أنظمة الطاقة الشمسية',
                description='تمديد وتوصيل أنظمة الطاقة الشمسية',
                order=1,
                is_active=True
            )
            db.session.add(solar_unit)
            db.session.commit()

    # معرف الوحدة لربط الدروس
    unit_id = solar_unit.id if solar_unit else None

    # 6. الدروس
    
    # --- مخرج 1 ---
    outcome1 = outcomes_map.get("1")
    if outcome1:
        lessons_outcome1 = [
            Lesson(
                title="مقدمة لأنظمة الطاقة الشمسية",
                content=\"\"\"<h2>مقدمة لأنظمة الطاقة الشمسية</h2>
                <p>الطاقة الشمسية هي الطاقة الناتجة عن أشعة الشمس وهي من أهم مصادر الطاقة المتجددة.</p>
                <h3>أنواع أشعة الشمس:</h3>
                <ul>
                    <li>أشعة الشمس المباشرة</li>
                    <li>أشعة الشمس المنتشرة</li>
                    <li>أشعة الشمس المنعكسة</li>
                </ul>
                <h3>أشعة الشمس من حيث الطول الموجي:</h3>
                <ul>
                    <li>الأشعة فوق البنفسجية</li>
                    <li>الأشعة المرئية</li>
                    <li>الأشعة تحت الحمراء</li>
                </ul>
                <h3>أجهزة قياس أشعة الشمس:</h3>
                <ul>
                    <li>البيروميتر</li>
                    <li>خلايا القياس الشمسية</li>
                    <li>مقياس الإشعاع الشمسي</li>
                </ul>\"\"\",
                learning_outcome_id=outcome1.id,
                order=1
            ),
            Lesson(
                title="مكونات النظام الشمسي غير المتصل بالشبكة",
                content=\"\"\"<h2>مكونات النظام الشمسي غير المتصل بالشبكة</h2>
                <h3>المكونات الرئيسية:</h3>
                <ol>
                    <li><strong>اللوح الشمسي:</strong> يحول أشعة الشمس إلى طاقة كهربائية</li>
                    <li><strong>منظم الشحن:</strong> يتحكم في عملية شحن البطارية</li>
                    <li><strong>البطارية:</strong> تخزن الطاقة الكهربائية</li>
                    <li><strong>العاكس (الإنفرتر):</strong> يحول التيار المستمر إلى تيار متناوب</li>
                </ol>
                <h3>أنواع اللوح الشمسية:</h3>
                <ul>
                    <li>لوح أحادي البلورة</li>
                    <li>لوح متعدد البلورة</li>
                    <li>لوح الشمسية ذات الأغشية الرقيقة</li>
                </ul>
                <h3>وظيفة منظم الشحن:</h3>
                <p>منظم الشحن يعمل على:</p>
                <ul>
                    <li>منع الشحن الزائد للبطارية</li>
                    <li>منع تفريغ البطارية بشكل عميق</li>
                    <li>تحسين كفاءة الشحن</li>
                </ul>\"\"\",
                learning_outcome_id=outcome1.id,
                order=2
            ),
            Lesson(
                title="تجهيز الأدوات والمعدات",
                content=\"\"\"<h2>تجهيز الأدوات والمعدات</h2>
                <h3>أدوات القياس:</h3>
                <ul>
                    <li>فولتميتر</li>
                    <li>أمبيروميتر</li>
                    <li>أوميتر</li>
                    <li>شريط قياس</li>
                </ul>
                <h3>أدوات التركيب:</h3>
                <ul>
                    <li>شنيور كهربائي</li>
                    <li>قصافة الكابلات</li>
                    <li>طقم مفكات</li>
                    <li>شاكوش</li>
                    <li>مسامير التثبيت</li>
                </ul>
                <h3>مهمات الوقاية الشخصية:</h3>
                <ul>
                    <li>الخوذة الواقية</li>
                    <li>نظارات الحماية</li>
                    <li>قفازات العمل</li>
                    <li>حذاء الوقاية</li>
                    <li>بالطو العمل</li>
                </ul>
                <h3>تجهيز الخامات:</h3>
                <ul>
                    <li>كابلات بأقطار مناسبة</li>
                    <li>موصلات وكابلاتجانبية</li>
                    <li>قواطع تيار مستمر</li>
                    <li>صندوق التوصيلات</li>
                </ul>\"\"\",
                learning_outcome_id=outcome1.id,
                order=3
            ),
            Lesson(
                title="تركيب مكونات النظام",
                content=\"\"\"<h2>تركيب مكونات النظام الشمسي</h2>
                <h3>خطوات تركيب اللوح الشمسي:</h3>
                <ol>
                    <li>اختيار الموقع المناسب للشمس</li>
                    <li>تثبيت حامل اللوح بزاوية مناسبة</li>
                    <li>تثبيت اللوح على الحامل</li>
                    <li>توصيل الكابلات</li>
                </ol>
                <h3>زاوية ميل اللوح:</h3>
                <p>تختلف زاوية ميل اللوح الشمسي حسب الموقع الجغرافي:</p>
                <ul>
                    <li>في مصر: زاوية ميل 30 درجة</li>
                    <li>في الشتاء: زيادة الزاوية بـ 15 درجة</li>
                    <li>في الصيف: نقصان الزاوية بـ 15 درجة</li>
                </ul>
                <h3>تثبيت منظم الشحن:</h3>
                <ul>
                    <li>تثبيت في مكان جاف</li>
                    <li>تجنب التعرض المباشر للشمس</li>
                    <li>التوصيل وفق المخطط</li>
                </ul>
                <h3>تثبيت البطارية:</h3>
                <ul>
                    <li>مكان جيد التهوية</li>
                    <li>تجنب الحرارة المباشرة</li>
                    <li>تثبيت آمن لمنع الحركة</li>
                </ul>\"\"\",
                learning_outcome_id=outcome1.id,
                order=4
            ),
            Lesson(
                title="توصيل الدائرة واختبار الأداء",
                content=\"\"\"<h2>توصيل الدائرة واختبار الأداء</h2>
                <h3>خطوات التوصيل:</h3>
                <ol>
                    <li>توصيل اللوح الشمسي بمنظم الشحن</li>
                    <li>توصيل البطارية بمنظم الشحن</li>
                    <li>توصيل العاكس بالبطارية</li>
                    <li>توصيل الحمل</li>
                </ol>
                <h3>فحوصات ما بعد التركيب:</h3>
                <ul>
                    <li>فحص جميع التوصيلات</li>
                    <li>قياس جهد الدائرة المفتوحة</li>
                    <li>قياس دائرة القصر</li>
                    <li>التحقق من عمل المنظم</li>
                    <li>فحص تشغيل العاكس</li>
                </ul>
                <h3>قياسات الجهد:</h3>
                <table border="1">
                    <tr><th>المكون</th><th>الجهد المتوقع</th></tr>
                    <tr><td>لوح شمسي 12 فولت</td><td>18-21 فولت</td></tr>
                    <tr><td>بطارية 12 فولت</td><td>12.6-14.4 فولت</td></tr>
                    <tr><td>مخرج العاكس</td><td>220 فولت</td></tr>
                </table>
                <h3>معايير السلامة:</h3>
                <ul>
                    <li>ارتداء مهمات الوقاية</li>
                    <li>فصل التيار قبل أي توصيل</li>
                    <li>التأكد من القطبية الصحيحة</li>
                </ul>\"\"\",
                learning_outcome_id=outcome1.id,
                order=5
            )
        ]
        
        for lesson in lessons_outcome1:
            lesson.unit_id = unit_id
            existing = Lesson.query.filter_by(title=lesson.title).first()
            if not existing:
                db.session.add(lesson)
        db.session.commit()
        
        # إضافة التجارب للدروس
        experiments_outcome1 = [
            Experiment(
                lesson_id=1,
                title="قياس شدة الإشعاع الشمسي",
                description="تجربة لقياس شدة الإشعاع الشمسي باستخدام البيروميتر",
                materials="بيروميتر، ورق رسم بياني",
                steps=\"\"\"1. وضع البيروميتر في مكان مفتوح
2. قراءة قيمة الإشعاع
3. تسجيل القراءة كل ساعة
4. رسم المنحنى البياني\"\"\"
            ),
            Experiment(
                lesson_id=2,
                title="اختبار اللوح الشمسي",
                description="تجربة لاختبار كفاءة اللوح الشمسي",
                materials="لوح شمسي، فولتميتر، أمبيروميتر، مصباح حمل",
                steps=\"\"\"1. توصيل اللوح بالفولتميتر وقياس الجهد
2. قياس تيار الدائرة القصيرة
3. توصيل الحمل وقياس القدرة
4. حساب الكفاءة\"\"\"
            ),
            Experiment(
                lesson_id=4,
                title="تركيب اللوح الشمسي",
                description="تجربة عملية لتركيب اللوح الشمسي على الحامل",
                materials="لوح شمسي، حامل، براغي، شنيور",
                steps=\"\"\"1. تحديد مكان التركيب
2. تثبيت الحامل
3. تركيب اللوح
4. ضبط زاوية الميل
5. التوصيل\"\"\"
            )
        ]
        
        for exp in experiments_outcome1:
            existing = Experiment.query.filter_by(title=exp.title).first()
            if not existing:
                db.session.add(exp)
        
        db.session.commit()
        
        # إضافة الأسئلة
        questions_outcome1 = [
            Question(
                lesson_id=1,
                question_text="ما هي أنواع أشعة الشمس من حيث الطول الموجي؟",
                options='{"أ":"فوق البنفسجية فقط","ب":"المرئية فقط","ج":"فوق البنفسجية والمرئية وتحت الحمراء","د":"تحت الحمراء فقط"}',
                correct_answer="ج"
            ),
            Question(
                lesson_id=1,
                question_text="أي من الأجهزة التالية يستخدم لقياس أشعة الشمس؟",
                options='{"أ":"الفروميتال","ب":"البيروميتر","ج":"الجلفانومتر","د":"الثيرمومتر"}',
                correct_answer="ب"
            ),
            Question(
                lesson_id=2,
                question_text="ما هي وظيفة منظم الشحن في النظام الشمسي؟",
                options='{"أ":"تحويل التيار","ب":"تخزين الطاقة","ج":"التحكم في شحن البطارية","د":"تكبير الجهد"}',
                correct_answer="ج"
            ),
            Question(
                lesson_id=2,
                question_text="أي نوع من اللوح الشمسية له أعلى كفاءة؟",
                options='{"أ":"متعدد البلورة","ب":"أحادي البلورة","ج":"الأغشية الرقيقة","د":"البلاستيكي"}',
                correct_answer="ب"
            ),
            Question(
                lesson_id=3,
                question_text="أي من أهمات الوقاية التالية يجب ارتداؤها أولاً؟",
                options='{"أ":"القفازات","ب":"نظارات الحماية","ج":"الخوذة","د":"حذاء الوقاية"}',
                correct_answer="ج"
            ),
            Question(
                lesson_id=4,
                question_text="ما هي زاوية ميل اللوح الشمسي المناسبة في مصر؟",
                options='{"أ":"15 درجة","ب":"30 درجة","ج":"45 درجة","د":"60 درجة"}',
                correct_answer="ب"
            ),
            Question(
                lesson_id=5,
                question_text="ما هو جهد اللوح الشمسي 12 فولت في الظروف القياسية؟",
                options='{"أ":"12 فولت","ب":"15 فولت","ج":"18-21 فولت","د":"24 فولت"}',
                correct_answer="ج"
            )
        ]
        
        for q in questions_outcome1:
            existing = Question.query.filter_by(question_text=q.question_text).first()
            if not existing:
                db.session.add(q)
        
        db.session.commit()
        
        # معايير التقييم
        criteria_outcome1 = [
            EvaluationCriterion(learning_outcome_id=outcome1.id, criterion="يرتدي ملابس مهمات الوقاية الشخصية", max_score=1),
            EvaluationCriterion(learning_outcome_id=outcome1.id, criterion="يفسر الرسم الهندسي للمخطط المعطى", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome1.id, criterion="يجهز العدد اللازمة للتركيب", max_score=1),
            EvaluationCriterion(learning_outcome_id=outcome1.id, criterion="يجهز الخامات اللازمة", max_score=1),
            EvaluationCriterion(learning_outcome_id=outcome1.id, criterion="يجهز مكونات النظام وفقاً للمخطط", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome1.id, criterion="يحدد أماكن التركيب", max_score=1),
            EvaluationCriterion(learning_outcome_id=outcome1.id, criterion="يحدد مسار سير الكابلات", max_score=1),
            EvaluationCriterion(learning_outcome_id=outcome1.id, criterion="يحدد أطوال الكابلات", max_score=1),
            EvaluationCriterion(learning_outcome_id=outcome1.id, criterion="يوصل الدائرة وفق المخطط", max_score=3),
            EvaluationCriterion(learning_outcome_id=outcome1.id, criterion="يشغل الدائرة والتأكد من عملها", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome1.id, criterion="يطبق معايير السلامة", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome1.id, criterion="يرتب مكان العمل", max_score=1)
        ]
        
        for criterion in criteria_outcome1:
            existing = EvaluationCriterion.query.filter_by(criterion=criterion.criterion).first()
            if not existing:
                db.session.add(criterion)
        
        db.session.commit()
    
    # --- مخرج 2 ---
    outcome2 = outcomes_map.get("2")
    if outcome2:
        lessons_outcome2 = [
            Lesson(
                title="مقدمة للأنظمة المتصلة بالشبكة",
                content=\"\"\"<h2>مقدمة للأنظمة المتصلة بالشبكة</h2>
                <p>الأنظمة المتصلة بالشبكة (On-Grid) هي أنظمة الطاقة الشمسية المرتبطة بشبكة الكهرباء الوطنية.</p>
                <h3>مميزات الأنظمة المتصلة بالشبكة:</h3>
                <ul>
                    <li>تكلفة أقل نظراً لعدم الحاجةلبطاريات</li>
                    <li>إمكانية بيع الفائض للشبكة</li>
                    <li>صيانة أقل</li>
                    <li>عمر افتراضي أطول</li>
                </ul>
                <h3>عيوب الأنظمة المتصلة بالشبكة:</h3>
                <ul>
                    <li>لا تعمل عند انقطاع التيار</li>
                    <li>تحتاج لموافقات شركة الكهرباء</li>
                    <li>تعقيد في التركيب</li>
                </ul>\"\"\",
                learning_outcome_id=outcome2.id,
                order=1
            ),
            Lesson(
                title="مكونات النظام المتصل بالشبكة",
                content=\"\"\"<h2>مكونات النظام المتصل بالشبكة</h2>
                <h3>المكونات الرئيسية:</h3>
                <ol>
                    <li><strong>اللوح الشمسي:</strong> إنتاج الطاقة</li>
                    <li><strong>إنفرتر متصل بالشبكة:</strong> تحويل التيار ومزامنة الشبكة</li>
                    <li><strong>لوحة التوزيع:</strong> التوصيل والحماية</li>
                    <li><strong>عداد ذكي:</strong> قياس الطاقة المباعة والمستهلكة</li>
                </ol>
                <h3>أنواع الإنفرترات المتصلة بالشبكة:</h3>
                <ul>
                    <li>إنفرتر سلسلة (String Inverter)</li>
                    <li>ميكروإنفرتر (Micro Inverter)</li>
                    <li>إنفرتر مركزي (Central Inverter)</li>
                </ul>\"\"\",
                learning_outcome_id=outcome2.id,
                order=2
            ),
            Lesson(
                title="تركيب النظام المتصل بالشبكة",
                content=\"\"\"<h2>تركيب النظام المتصل بالشبكة</h2>
                <h3>خطوات التركيب:</h3>
                <ol>
                    <li>دراسة الموقع وتحديد الإتجاه</li>
                    <li>تصميم النظام حسب الاستهلاك</li>
                    <li>تركيب اللوح على السطح</li>
                    <li>توصيل الإنفرتر</li>
                    <li>التوصيل بلوحة المنزل</li>
                    <li>التوصيل بشبكة الكهرباء</li>
                </ol>
                <h3>زاوية الميل والإتجاه:</h3>
                <ul>
                    <li>الإتجاه: جنوب</li>
                    <li>زاوية الميل: 25-35 درجة</li>
                    <li>تجنب الظل</li>
                </ul>\"\"\",
                learning_outcome_id=outcome2.id,
                order=3
            ),
            Lesson(
                title="اختبار وتشغيل النظام",
                content=\"\"\"<h2>اختبار وتشغيل النظام</h2>
                <h3>فحوصات ما قبل التشغيل:</h3>
                <ul>
                    <li>فحص التوصيلات</li>
                    <li>فحص التأريض</li>
                    <li>فحص قاطع التيار</li>
                    <li>التحقق من جهد الدخل</li>
                </ul>
                <h3>معايير الأداء:</h3>
                <table border="1">
                    <tr><th>المعيار</th><th>القيمة</th></tr>
                    <tr><td>كفاءة الإنفرتر</td><td>95-98%</td></tr>
                    <tr><td>جهد الدخل</td><td>يتوافق مع المواصفات</td></tr>
                    <tr><td>تردد التيار</td><td>50 هرتز</td></tr>
                </table>\"\"\",
                learning_outcome_id=outcome2.id,
                order=4
            )
        ]
        
        for lesson in lessons_outcome2:
            lesson.unit_id = unit_id
            existing = Lesson.query.filter_by(title=lesson.title).first()
            if not existing:
                db.session.add(lesson)
        
        db.session.commit()
        
        # أسئلة مخرج التعلم الثاني
        questions_outcome2 = [
            Question(
                lesson_id=6,
                question_text="ما هي الميزة الرئيسية للأنظمة المتصلة بالشبكة؟",
                options='{"أ":"تعمل عند انقطاع التيار","ب":"لا تحتاج بطاريات","ج":"تكلفة عالية","د":"صيانة مستمرة"}',
                correct_answer="ب"
            ),
            Question(
                lesson_id=7,
                question_text="ما وظيفة الميكروإنفرتر مع الألواح الشمسية؟",
                options='{"أ":"تخزين الطاقة","ب":"تحسين أداء كل لوح","ج":"تكبير الجهد","د":"قياس الطاقة"}',
                correct_answer="ب"
            ),
            Question(
                lesson_id=8,
                question_text="ما هو الإتجاه الأمثل لتركيب الألواح الشمسية في مصر؟",
                options='{"أ":"شمال","ب":"جنوب","ج":"شرق","د":"غرب"}',
                correct_answer="ب"
            )
        ]
        
        for q in questions_outcome2:
            existing = Question.query.filter_by(question_text=q.question_text).first()
            if not existing:
                db.session.add(q)
        
        db.session.commit()
        
        # معايير التقييم
        criteria_outcome2 = [
            EvaluationCriterion(learning_outcome_id=outcome2.id, criterion="يرتدي ملابس مهمات الوقاية الشخصية", max_score=1),
            EvaluationCriterion(learning_outcome_id=outcome2.id, criterion="يفسر الرسم الهندسي للمخطط المعطى", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome2.id, criterion="يجهز العدد اللازمة للتركيب", max_score=1),
            EvaluationCriterion(learning_outcome_id=outcome2.id, criterion="يجهز الخامات اللازمة", max_score=1),
            EvaluationCriterion(learning_outcome_id=outcome2.id, criterion="يحدد أماكن التركيب", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome2.id, criterion="يحدد مسار الكابلات", max_score=1),
            EvaluationCriterion(learning_outcome_id=outcome2.id, criterion="يوصل الدائرة وفق المخطط", max_score=3),
            EvaluationCriterion(learning_outcome_id=outcome2.id, criterion="يشغل الدائرة والتأكد من عملها", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome2.id, criterion="يطبق معايير السلامة", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome2.id, criterion="يرتب مكان العمل", max_score=1)
        ]
        
        for criterion in criteria_outcome2:
            existing = EvaluationCriterion.query.filter_by(criterion=criterion.criterion).first()
            if not existing:
                db.session.add(criterion)
        
        db.session.commit()
    
    # --- مخرج 3 ---
    outcome3 = outcomes_map.get("3")
    if outcome3:
        lessons_outcome3 = [
            Lesson(
                title="مقدمة لصيانة أنظمة الطاقة الشمسية",
                content=\"\"\"<h2>مقدمة لصيانة أنظمة الطاقة الشمسية</h2>
                <p>الصيانة الوقائية هي الأنشطة التي تهدف إلى منع حدوث الأعطال وإطالة عمر المنظومة.</p>
                <h3>أهمية الصيانة:</h3>
                <ul>
                    <li>إطالة عمر المنظومة</li>
                    <li>الحفاظ على كفاءة الإنتاج</li>
                    <li>منع الأعطال المفاجئة</li>
                    <li>توفير تكلفة الإصلاح</li>
                </ul>
                <h3>أنواع الصيانة:</h3>
                <ol>
                    <li>الصيانة الوقائية</li>
                    <li>الصيانة الدورية</li>
                    <li>الصيانة التصحيحية</li>
                </ol>\"\"\",
                learning_outcome_id=outcome3.id,
                order=1
            ),
            Lesson(
                title="فحص مكونات النظام",
                content=\"\"\"<h2>فحص مكونات النظام</h2>
                <h3>فحص اللوح الشمسي:</h3>
                <ul>
                    <li>فحص نظافة السطح</li>
                    <li>فحص التوصيلات</li>
                    <li>قياس الجهد والتيار</li>
                    <li>فحص الأضرار الميكانيكية</li>
                </ul>
                <h3>فحص البطارية:</h3>
                <ul>
                    <li>فحص مستوى الإلكتروليت</li>
                    <li>قياس الجهد</li>
                    <li>فحص التوصيلات</li>
                    <li>فحص العمر الافتراضي</li>
                </ul>
                <h3>فحص الإنفرتر:</h3>
                <ul>
                    <li>فحص المضخة</li>
                    <li>فحص الحرارة</li>
                    <li>فحص رسائل الخطأ</li>
                    <li>فحص كفاءة التحويل</li>
                </ul>\"\"\",
                learning_outcome_id=outcome3.id,
                order=2
            ),
            Lesson(
                title="فحص منظومة التأريض",
                content=\"\"\"<h2>فحص منظومة التأريض</h2>
                <h3>أهمية التأريض:</h3>
                <ul>
                    <li>حماية الأشخاص من الصعق</li>
                    <li>حماية الأجهزة من الجهد الزائد</li>
                    <li>استقرار جهد النظام</li>
                </ul>
                <h3>فحص التأريض:</h3>
                <ol>
                    <li>فحص موصل التأريض</li>
                    <li>قياس مقاومة التأريض</li>
                    <li>فصل التوصيلات المؤرضة</li>
                    <li>فحص قضيب التأريض</li>
                </ol>
                <h3>مقاومة التأريض:</h3>
                <p>يجب أن تكون مقاومة التأريض أقل من 5 أوم</p>\"\"\",
                learning_outcome_id=outcome3.id,
                order=3
            ),
            Lesson(
                title="صيانة منظم الشحن والعاكس",
                content=\"\"\"<h2>صيانة منظم الشحن والعاكس</h2>
                <h3>صيانة منظم الشحن:</h3>
                <ul>
                    <li>فحص التوصيلات</li>
                    <li>فحص المرشحات</li>
                    <li>تحديث البرمجيات</li>
                    <li>فحص درجة الحرارة</li>
                </ul>
                <h3>صيانة العاكس (الإنفرتر):</h3>
                <ul>
                    <li>فحص نظام التبريد</li>
                    <li>فحص المرشحات</li>
                    <li>فحص المحولات</li>
                    <li>فحص المكثفات</li>
                </ul>
                <h3>أعطال الشائعة:</h3>
                <ul>
                    <li>ارتفاع درجة الحرارة</li>
                    <li>ضوضاء غير طبيعية</li>
                    <li>رسائل خطأ</li>
                    <li>انخفاض الكفاءة</li>
                </ul>\"\"\",
                learning_outcome_id=outcome3.id,
                order=4
            )
        ]
        
        for lesson in lessons_outcome3:
            lesson.unit_id = unit_id
            existing = Lesson.query.filter_by(title=lesson.title).first()
            if not existing:
                db.session.add(lesson)
        
        db.session.commit()
        
        # أسئلة مخرج التعلم الثالث
        questions_outcome3 = [
            Question(
                lesson_id=10,
                question_text="ما هي أهمية الصيانة الوقائية؟",
                options='{"أ":"إصلاح الأعطال فقط","ب":"منع حدوث الأعطال","ج":"تغيير المكونات","د":"زيادة التكلفة"}',
                correct_answer="ب"
            ),
            Question(
                lesson_id=11,
                question_text="ما الذي يجب فحصه في اللوح الشمسي؟",
                options='{"أ":"اللون فقط","ب":"النظافة والتوصيلات والجهد","ج":"الوزن","د":"الحجم"}',
                correct_answer="ب"
            ),
            Question(
                lesson_id=12,
                question_text="ما القيمة المطلوبة لمقاومة التأريض؟",
                options='{"أ":"أقل من 50 أوم","ب":"أقل من 5 أوم","ج":"أكثر من 100 أوم","د":"لا يهم"}',
                correct_answer="ب"
            )
        ]
        
        for q in questions_outcome3:
            existing = Question.query.filter_by(question_text=q.question_text).first()
            if not existing:
                db.session.add(q)
        
        db.session.commit()
        
        # معايير التقييم
        criteria_outcome3 = [
            EvaluationCriterion(learning_outcome_id=outcome3.id, criterion="يرتدي ملابس مهمات الوقاية الشخصية", max_score=1),
            EvaluationCriterion(learning_outcome_id=outcome3.id, criterion="يجهز العدد اللازمة للصيانة", max_score=1),
            EvaluationCriterion(learning_outcome_id=outcome3.id, criterion="يفحص سلامة التوصيلات", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome3.id, criterion="يقيس جهد الدائرة المفتوحة", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome3.id, criterion="يقيس دائرة القصر", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome3.id, criterion="يفحص تشغيل العاكس", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome3.id, criterion="يفحص أجهزة التحكم والحماية", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome3.id, criterion="يفحص منظومة التأريض", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome3.id, criterion="يفحص منظم الشحن", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome3.id, criterion="يختبر حمل البطارية", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome3.id, criterion="يشغل الدائرة والتأكد من عملها", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome3.id, criterion="يطبق معايير السلامة", max_score=2),
            EvaluationCriterion(learning_outcome_id=outcome3.id, criterion="يرتب مكان العمل", max_score=1)
        ]
        
        for criterion in criteria_outcome3:
            existing = EvaluationCriterion.query.filter_by(criterion=criterion.criterion).first()
            if not existing:
                db.session.add(criterion)
        
        db.session.commit()

"""

# Combine parts
new_content = part1 + new_init_data + "\n\n" + part2

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(new_content)

print("File updated successfully")
