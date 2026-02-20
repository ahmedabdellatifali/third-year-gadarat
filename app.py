# -*- coding: utf-8 -*-
"""
برنامج فني تركيبات كهربية - وحدة تمديد وتوصيل أنظمة الطاقة الشمسية
برنامج تفاعلي لدمج مخرجات التعلم مع دروس الوحدة
"""

from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import os
import json

app = Flask(__name__)

# إضافة فلتر JSON للقوالب
@app.template_filter('from_json')
def from_json_filter(s):
    try:
        return json.loads(s)
    except:
        return {}

app.config['SECRET_KEY'] = 'solar_energy_secret_key_2024'
if os.environ.get('VERCEL'):
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:////tmp/solar_energy.db'
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///solar_energy.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ==================== نماذج قاعدة البيانات ====================

class Grade(db.Model):
    """نموذج الصف الدراسي"""
    id = db.Column(db.Integer, primary_key=True)
    grade_number = db.Column(db.Integer, nullable=False)  # 1، 2، 3
    name = db.Column(db.String(50), nullable=False)  # اسم الصف
    
    semesters = db.relationship('Semester', backref='grade', lazy=True)

class Semester(db.Model):
    """نموذج الفصل الدراسي"""
    id = db.Column(db.Integer, primary_key=True)
    grade_id = db.Column(db.Integer, db.ForeignKey('grade.id'), nullable=False)
    semester_number = db.Column(db.Integer, nullable=False)  # 1 أو 2
    academic_year = db.Column(db.String(20))  # السنة الدراسية
    
    units = db.relationship('Unit', backref='semester', lazy=True)

class Unit(db.Model):
    """نموذج الوحدة"""
    id = db.Column(db.Integer, primary_key=True)
    semester_id = db.Column(db.Integer, db.ForeignKey('semester.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    order = db.Column(db.Integer, default=1)
    is_active = db.Column(db.Boolean, default=True)  # هل الوحدة مفعلة

class Student(db.Model):
    """نموذج الطالب"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    student_id = db.Column(db.String(20), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    grade_id = db.Column(db.Integer, db.ForeignKey('grade.id'))  # رقم الصف
    semester_id = db.Column(db.Integer, db.ForeignKey('semester.id'))  # الفصل الدراسي
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    grade = db.relationship('Grade', backref='students')
    semester = db.relationship('Semester', backref='students')
    evaluations = db.relationship('Evaluation', backref='student', lazy=True)

class Lesson(db.Model):
    """نموذج الدرس"""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    learning_outcome_id = db.Column(db.Integer, db.ForeignKey('learning_outcome.id'))
    unit_id = db.Column(db.Integer, db.ForeignKey('unit.id'))  # الوحدة المرتبطة
    order = db.Column(db.Integer, default=1)
    
    unit = db.relationship('Unit', backref=db.backref('lessons', lazy=True))
    experiments = db.relationship('Experiment', backref='lesson', lazy=True)
    questions = db.relationship('Question', backref='lesson', lazy=True)

class LearningOutcome(db.Model):
    """نموذج مخرج التعلم"""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    code = db.Column(db.String(50))
    start_date = db.Column(db.Date)  # تاريخ بداية المخرج
    end_date = db.Column(db.Date)  # تاريخ نهاية المخرج
    lessons = db.relationship('Lesson', backref='learning_outcome', lazy=True)
    criteria = db.relationship('EvaluationCriterion', backref='learning_outcome', lazy=True)

class Experiment(db.Model):
    """نموذج التجربة العملية"""
    id = db.Column(db.Integer, primary_key=True)
    lesson_id = db.Column(db.Integer, db.ForeignKey('lesson.id'))
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    image_path = db.Column(db.String(200))
    steps = db.Column(db.Text)
    materials = db.Column(db.Text)

class Question(db.Model):
    """نموذج السؤال"""
    id = db.Column(db.Integer, primary_key=True)
    lesson_id = db.Column(db.Integer, db.ForeignKey('lesson.id'))
    question_text = db.Column(db.Text, nullable=False)
    options = db.Column(db.Text)  # JSON string for options
    correct_answer = db.Column(db.String(10))
    question_type = db.Column(db.String(20), default='multiple_choice')

class EvaluationCriterion(db.Model):
    """نموذج معيار التقييم"""
    id = db.Column(db.Integer, primary_key=True)
    learning_outcome_id = db.Column(db.Integer, db.ForeignKey('learning_outcome.id'))
    criterion = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    max_score = db.Column(db.Float, default=1.0)

class Evaluation(db.Model):
    """نموذج التقييم"""
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'))
    learning_outcome_id = db.Column(db.Integer, db.ForeignKey('learning_outcome.id'))
    criterion_id = db.Column(db.Integer, db.ForeignKey('evaluation_criterion.id'))
    score = db.Column(db.Float)
    evaluator_name = db.Column(db.String(100))
    notes = db.Column(db.Text)
    evaluated_at = db.Column(db.DateTime, default=datetime.utcnow)

class LessonProgress(db.Model):
    """نموذج متابعة تقدم الطالب في الدروس"""
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'))
    lesson_id = db.Column(db.Integer, db.ForeignKey('lesson.id'))
    completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime)
    quiz_score = db.Column(db.Integer)  # درجة الاختبار
    quiz_completed = db.Column(db.Boolean, default=False)
    
    student = db.relationship('Student', backref='lesson_progress')
    lesson = db.relationship('Lesson', backref='student_progress')


class OutcomeProgress(db.Model):
    """نموذج متابعة تقدم الطالب على كل مخرج"""
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'))
    learning_outcome_id = db.Column(db.Integer, db.ForeignKey('learning_outcome.id'))
    passed = db.Column(db.Boolean, default=False)  # هل اجتاز المخرج
    attempts = db.Column(db.Integer, default=0)  # عدد المحاولات
    first_attempt_date = db.Column(db.DateTime)  # تاريخ المحاولة الأولى
    second_attempt_date = db.Column(db.DateTime)  # تاريخ المحاولة الثانية (أسبوع من نهاية المخرج)
    second_attempt_used = db.Column(db.Boolean, default=False)  # هل استخدم الفرصة الثانية
    final_score = db.Column(db.Float)  # الدرجة النهائية
    evaluated_at = db.Column(db.DateTime)  # تاريخ التقييم
    
    student = db.relationship('Student', backref='outcome_progress')
    learning_outcome = db.relationship('LearningOutcome', backref='student_progress')


class Teacher(db.Model):
    """نموذج المعلم المقيم"""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# ==================== البيانات الأساسية ====================

def initialize_data():
    """تهيئة البيانات الأساسية"""
    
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
        {"code": "1", "title": "تركيب أنظمة التغذية الكهربية غير المتصلة بالشبكة", "description": "يتمكن الطالب من تركيب أنظمة التغذية الكهربية غير المتصلة بالشبكة وفقاً للمعايير الفنية"},
        {"code": "2", "title": "تركيب أنظمة التغذية الكهربية المتصلة بالشبكة", "description": "يتمكن الطالب من تركيب أنظمة التغذية الكهربية المتصلة بالشبكة وفقاً للمعايير الفنية"},
        {"code": "3", "title": "صيانة الأنظمة الكهربية", "description": "يتمكن الطالب من صيانة الأنظمة الكهربية وفق معايير السلامة والصحة المهنية"}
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
            title='وحدة التركيبات الكهربية'
        ).first()
        
        if not solar_unit:
            solar_unit = Unit(
                semester_id=grade3_sem2.id,
                title='وحدة التركيبات الكهربية',
                description='تركيب وصيانة الأنظمة الكهربية',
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
                title="مقدمة لأنظمة التغذية الكهربية",
                content="""<h2>مقدمة لأنظمة التغذية الكهربية</h2>
                <p>أنظمة التغذية الكهربية هي الأساس لتشغيل الأجهزة والمعدات، وتنقسم إلى مصادر تقليدية ومتجددة.</p>
                <h3>أنواع مصادر الطاقة:</h3>
                <ul>
                    <li>الشبكة الكهربائية الموحدة</li>
                    <li>المولدات الكهربائية (ديزل/بنزين)</li>
                    <li>مصادر الطاقة المتجددة (شمسية/رياح)</li>
                </ul>
                <h3>خصائص التيار الكهربي:</h3>
                <ul>
                    <li>التيار المستمر (DC)</li>
                    <li>التيار المتردد (AC)</li>
                    <li>الجهد والتردد</li>
                </ul>
                <h3>أجهزة القياس الأساسية:</h3>
                <ul>
                    <li>الفولتميتر (لقياس الجهد)</li>
                    <li>الأميتر (لقياس التيار)</li>
                    <li>الواتميتر (لقياس القدرة)</li>
                </ul>""",
                learning_outcome_id=outcome1.id,
                order=1
            ),
            Lesson(
                title="مكونات أنظمة التغذية المنفصلة",
                content="""<h2>مكونات أنظمة التغذية المنفصلة</h2>
                <h3>المكونات الرئيسية:</h3>
                <ol>
                    <li><strong>مصدر الطاقة:</strong> (مولد أو ألواح أو بطاريات)</li>
                    <li><strong>وحدة التحكم:</strong> لتنظيم الجهد والتيار</li>
                    <li><strong>وحدة التخزين:</strong> (بطاريات) لتخزين الطاقة</li>
                    <li><strong>وحدة التحويل (الإنفرتر):</strong> لتحويل التيار المستمر لتيار متردد</li>
                </ol>
                <h3>أنواع مصادر الطاقة المنفصلة:</h3>
                <ul>
                    <li>مولدات الديزل</li>
                    <li>أنظمة الطاقة الشمسية المستقلة</li>
                    <li>أنظمة الرياح الصغيرة</li>
                </ul>
                <h3>وظيفة وحدة التحكم:</h3>
                <p>تعمل وحدة التحكم على:</p>
                <ul>
                    <li>حماية البطاريات من الشحن الزائد</li>
                    <li>تنظيم تدفق الطاقة للأحمال</li>
                    <li>مراقبة حالة النظام</li>
                </ul>""",
                learning_outcome_id=outcome1.id,
                order=2
            ),
            Lesson(
                title="تجهيز الأدوات والمعدات",
                content="""<h2>تجهيز الأدوات والمعدات</h2>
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
                </ul>""",
                learning_outcome_id=outcome1.id,
                order=3
            ),
            Lesson(
                title="تركيب مكونات النظام",
                content="""<h2>تركيب مكونات نظام التغذية</h2>
                <h3>خطوات التركيب:</h3>
                <ol>
                    <li>تحديد موقع مصدر الطاقة (مولد/ألواح)</li>
                    <li>تثبيت حوامل التثبيت بإحكام</li>
                    <li>تركيب وحدة التحكم في مكان مناسب</li>
                    <li>توصيل الكابلات الرئيسية</li>
                </ol>
                <h3>اعتبارات التركيب:</h3>
                <ul>
                    <li>تأمين المكونات ضد العوامل الجوية</li>
                    <li>توفير التهوية الجيدة للبطاريات</li>
                    <li>سهولة الوصول للصيانة</li>
                </ul>
                <h3>تثبيت وحدة التحكم:</h3>
                <ul>
                    <li>تثبيت في مكان جاف</li>
                    <li>تجنب التعرض المباشر للحرارة</li>
                    <li>التوصيل وفق المخطط الكهربي</li>
                </ul>""",
                learning_outcome_id=outcome1.id,
                order=4
            ),
            Lesson(
                title="توصيل الدائرة واختبار الأداء",
                content="""<h2>توصيل الدائرة واختبار الأداء</h2>
                <h3>خطوات التوصيل:</h3>
                <ol>
                    <li>توصيل البطارية بوحدة التحكم أولاً</li>
                    <li>توصيل مصدر الطاقة بوحدة التحكم</li>
                    <li>توصيل الإنفرتر بالبطارية</li>
                    <li>توصيل الأحمال الكهربية</li>
                </ol>
                <h3>فحوصات ما بعد التركيب:</h3>
                <ul>
                    <li>فحص جميع التوصيلات</li>
                    <li>قياس جهد المصدر</li>
                    <li>التحقق من عمل وحدة التحكم</li>
                    <li>فحص تشغيل الإنفرتر</li>
                </ul>
                <h3>قياسات الجهد القياسية:</h3>
                <table border="1">
                    <tr><th>المكون</th><th>الجهد المتوقع</th></tr>
                    <tr><td>مصدر الطاقة</td><td>حسب المواصفات</td></tr>
                    <tr><td>بطارية 12 فولت</td><td>12.6-14.4 فولت</td></tr>
                    <tr><td>مخرج الإنفرتر</td><td>220 فولت</td></tr>
                </table>""",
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
                title="قياس الجهد والتيار",
                description="تجربة لقياس الجهد والتيار باستخدام جهاز الملتيميتر",
                materials="ملتيميتر، بطارية، مقاومة، أسلاك توصيل",
                steps="""1. ضبط الملتيميتر على وضع قياس الجهد
2. قياس جهد المصدر
3. ضبط الملتيميتر على وضع قياس التيار
4. توصيل الحمل وقياس التيار المار"""
            ),
            Experiment(
                lesson_id=2,
                title="اختبار مصدر الطاقة",
                description="تجربة لاختبار كفاءة مصدر الطاقة (بطارية/مولد)",
                materials="مصدر طاقة، فولتميتر، أمبيروميتر، حمل كهربي",
                steps="""1. قياس جهد المصدر بدون حمل
2. توصيل الحمل وقياس الجهد مرة أخرى
3. قياس التيار المسحوب
4. حساب القدرة الكهربية"""
            ),
            Experiment(
                lesson_id=4,
                title="تركيب مصدر الطاقة",
                description="تجربة عملية لتركيب وتثبيت مصدر الطاقة",
                materials="مصدر طاقة، حامل تثبيت، أدوات تركيب",
                steps="""1. تحديد مكان التركيب
2. تثبيت الحامل
3. تركيب المصدر بإحكام
4. توصيل كابلات الخرج"""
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
                content="""<h2>مقدمة للأنظمة المتصلة بالشبكة</h2>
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
                </ul>""",
                learning_outcome_id=outcome2.id,
                order=1
            ),
            Lesson(
                title="مكونات النظام المتصل بالشبكة",
                content="""<h2>مكونات النظام المتصل بالشبكة</h2>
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
                </ul>""",
                learning_outcome_id=outcome2.id,
                order=2
            ),
            Lesson(
                title="تركيب النظام المتصل بالشبكة",
                content="""<h2>تركيب النظام المتصل بالشبكة</h2>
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
                </ul>""",
                learning_outcome_id=outcome2.id,
                order=3
            ),
            Lesson(
                title="اختبار وتشغيل النظام",
                content="""<h2>اختبار وتشغيل النظام</h2>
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
                </table>""",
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
                content="""<h2>مقدمة لصيانة أنظمة الطاقة الشمسية</h2>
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
                </ol>""",
                learning_outcome_id=outcome3.id,
                order=1
            ),
            Lesson(
                title="فحص مكونات النظام",
                content="""<h2>فحص مكونات النظام</h2>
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
                </ul>""",
                learning_outcome_id=outcome3.id,
                order=2
            ),
            Lesson(
                title="فحص منظومة التأريض",
                content="""<h2>فحص منظومة التأريض</h2>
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
                <p>يجب أن تكون مقاومة التأريض أقل من 5 أوم</p>""",
                learning_outcome_id=outcome3.id,
                order=3
            ),
            Lesson(
                title="صيانة منظم الشحن والعاكس",
                content="""<h2>صيانة منظم الشحن والعاكس</h2>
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
                </ul>""",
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

    # ==================== إضافة وحدة مهارات تطوير الذات ====================
    self_dev_unit = None
    if grade3_sem2:
        self_dev_unit = Unit.query.filter_by(
            semester_id=grade3_sem2.id,
            title='وحدة مهارات تطوير الذات'
        ).first()
        
        if not self_dev_unit:
            self_dev_unit = Unit(
                semester_id=grade3_sem2.id,
                title='وحدة مهارات تطوير الذات',
                description='مهارات تطوير الذات',
                order=2,
                is_active=True
            )
            db.session.add(self_dev_unit)
            db.session.commit()

    self_dev_unit_id = self_dev_unit.id if self_dev_unit else None

    # ==================== مخرجات التعلم لوحدة مهارات تطوير الذات ====================
    
    # مخرج 1: مفهوم تطوير الذات وأهميته
    outcome_s1 = LearningOutcome.query.filter_by(code="S1").first()
    if not outcome_s1:
        outcome_s1 = LearningOutcome(
            code="S1",
            title="مفهوم تطوير الذات وأهميته",
            description="يتمكن الطالب من فهم مفهوم التطوير الذاتي وأهميته والهدف منه"
        )
        db.session.add(outcome_s1)
        db.session.commit()
    
    # مخرج 2: اكتشاف نقاط القوة الذاتية
    outcome_s2 = LearningOutcome.query.filter_by(code="S2").first()
    if not outcome_s2:
        outcome_s2 = LearningOutcome(
            code="S2",
            title="اكتشاف نقاط القوة الذاتية",
            description="يتمكن الطالب من اكتشاف نقاط قوته الذاتية من خلال مصادر متعددة"
        )
        db.session.add(outcome_s2)
        db.session.commit()
    
    # مخرج 3: التخطيط لتطوير الذات
    outcome_s3 = LearningOutcome.query.filter_by(code="S3").first()
    if not outcome_s3:
        outcome_s3 = LearningOutcome(
            code="S3",
            title="التخطيط لتطوير الذات",
            description="يتمكن الطالب من وضع خطة لتطوير ذاته وفقاً للتحليل الرباعي"
        )
        db.session.add(outcome_s3)
        db.session.commit()
    
    # مخرج 4: مهارات المستقبل والسيرة الذاتية
    outcome_s4 = LearningOutcome.query.filter_by(code="S4").first()
    if not outcome_s4:
        outcome_s4 = LearningOutcome(
            code="S4",
            title="مهارات المستقبل والسيرة الذاتية",
            description="يتمكن الطالب من تحديد مهارات المستقبل وإعداد سيرة ذاتية احترافية"
        )
        db.session.add(outcome_s4)
        db.session.commit()

    # ==================== الدروس ====================
    
    # --- دروس مخرج 1: مفهوم تطوير الذات ---
    lessons_s1 = [
        Lesson(
            title="مفهوم التطوير الذاتي",
            content="""<h2>مفهوم التطوير الذاتي</h2>
            <p>يعرف تطوير الذات علي أنه السعي وراء تطوير النفس وتحسين القدرات والامكانيات الشخصية كالقدرات العقلية والقدرات الفكرية والقدرة علي التركيز وتحسين مهارة التواصل وفهم الآخرين ومهارة التعامل مع الذات والسيطرة علي ردود الأفعال وتقوية كل مواطن الضعف في الشخصية.</p>
            <p>ويعرف التطوير الذاتي أيضاً بأنه عبارة عن نشاطات تطور الوعي والهوية وتطور المواهب والامكانيات وتكون اساس الإنسان وتسهل فرص العمل وتحسن معيشة الحياه.</p>
            <h3>أهم أساليب تطوير الذات:</h3>
            <ol>
                <li>الطموح الشخصي</li>
                <li>تحديد واعرف مهاراتك بشكل واضح</li>
                <li>اتباع دورات تدريبية</li>
                <li>قراءة الكتب والمجلات المتخصصة</li>
                <li>المشاركة في المؤتمرات</li>
                <li>بناء العلاقات الجديدة وتقويتها</li>
                <li>تعلم مهارات التواصل</li>
                <li>بناء الثقة بالنفس</li>
                <li>مرافقة الاشخاص الناجحين</li>
                <li>تعلم لغة جديدة</li>
            </ol>""",
            learning_outcome_id=outcome_s1.id,
            order=1
        ),
        Lesson(
            title="أهمية التطوير الذاتي",
            content="""<h2>أهمية التطوير الذاتي</h2>
            <h3>أهمية تطوير الذات:</h3>
            <ol>
                <li><strong>تحقيق الأهداف:</strong> يساعد تطوير الذات على الوصول الي الأهداف والغايات التي يسعي اليها الإنسان ويحسن من طرق التواصل مع الآخرين</li>
                <li><strong>إظهار المميزات:</strong> تساعد مهارة تطوير الذات الي إظهار قوة الإنسان الداخلية وكل المميزات الموجودة فيه مما يزيد من الشعور بالسعادة والفرح</li>
                <li><strong>مواجهة العوائق:</strong> تنمية الذات تساهم في زيادة قدرة الإنسان علي التصدي لكل العوائق التي تقف في طريق حياته ومواجهه المصاعب</li>
                <li><strong>تحقيق التقدم:</strong> عملية التطوير الذاتي تساعد الإنسان في الحصول علي مكانة مرتفعة في العمل ورفع مستواه العلمي والعملي</li>
                <li><strong>التفكير الصحيح:</strong> التطوير الذاتي يزيد قدرة الإنسان علي التفكير الصحيح لفتح مجالات واسعة في المجال العملي والاجتماعي</li>
                <li><strong>الثقة بالنفس:</strong> مهارة التطوير الذاتي تساهم في زيادة ثقه الإنسان بنفسه وقدرته علي التحدث مع الآخرين</li>
                <li><strong>الاستقلالية:</strong> التطوير الذاتي يجعل الإنسان يعتمد علي نفسه بدلاً من الاعتماد على الآخرين</li>
            </ol>""",
            learning_outcome_id=outcome_s1.id,
            order=2
        ),
        Lesson(
            title="الهدف من التطوير الذاتي",
            content="""<h2>الهدف من التطوير الذاتي</h2>
            <h3>أهداف التطوير الذاتي:</h3>
            <ol>
                <li><strong>تحقيق الأهداف:</strong> يساعد الي الوصول الي الأهداف والغايات التي يسعي اليها الإنسان</li>
                <li><strong>تحسين التواصل:</strong> يحسن من طرق التواصل مع الآخرين والتعبير عن المشاعر والاحاسيس</li>
                <li><strong>احترام الذات:</strong> يجعل الشخص يحترم ذاته ويحبها</li>
                <li><strong>تحسين المهارات:</strong> تحسين المهارات الشخصية والعقلية من خلال التطوير المستمر</li>
                <li><strong>النجاح:</strong> تشجيع وتحفيز الإنسان علي النجاح في حياته</li>
                <li><strong>التوازن:</strong> ايجاد التوافق والتوازن بين الحياه والعمل بطريقة ممتازة</li>
            </ol>""",
            learning_outcome_id=outcome_s1.id,
            order=3
        ),
        Lesson(
            title="السيرة الذاتية",
            content="""<h2>السيرة الذاتية</h2>
            <p>السيرة الذاتية هي المستند الذي يوضح مؤهلاتك وخبراتك ومهاراتك للم prospective employer.</p>
            <h3>مكونات السيرة الذاتية:</h3>
            <ol>
                <li><strong>المعلومات الشخصية:</strong> الاسم، الجنسية، تاريخ الميلاد، مكان الإقامة، رقم الهوية</li>
                <li><strong>المؤهلات العلمية:</strong> الشهادات والدورات التدريبية</li>
                <li><strong>الخبرات العملية:</strong>_jobs السابقة</li>
                <li><strong>المهارات:</strong> المهارات الشخصية والمهنية</li>
                <li><strong>معلومات الاتصال:</strong> الهاتف، الجوال، البريد الإلكتروني، العنوان</li>
            </ol>
            <h3>نصائح لكتابة السيرة الذاتية:</h3>
            <ul>
                <li>كون واضحاً ومختصراً</li>
                <li>أكد على إنجازاتك</li>
                <li>استخدم كلمات مفتاحية ذات صلة</li>
                <li>راجعها عدة مرات قبل الإرسال</li>
            </ul>""",
            learning_outcome_id=outcome_s1.id,
            order=4
        )
    ]
    
    for lesson in lessons_s1:
        lesson.unit_id = self_dev_unit_id
        existing = Lesson.query.filter_by(title=lesson.title).first()
        if not existing:
            db.session.add(lesson)
    db.session.commit()

    # --- دروس مخرج 2: اكتشاف نقاط القوة ---
    lessons_s2 = [
        Lesson(
            title="مفهوم نقاط القوة",
            content="""<h2>مفهوم نقاط القوة</h2>
            <p>يولد كل شخص ولديه مجموعة متميزة من المواهب الفطرية التي تبدو واضحة في سن مبكرة ويمكن أن تتحول الي مواطن قوة إذا توافرت التدريبات.</p>
            <h3>معادلة نقاط القوة:</h3>
            <p><strong>الموهبة × الاستثمار = مواطن قوة</strong></p>
            <p>حيث أن:</p>
            <ul>
                <li>الموهبة: نمط طبيعي من التفكير أو المشاعر</li>
                <li>الاستثمار: الوقت المستغرق للتدريب بهدف الارتقاء بالمهارات</li>
                <li>مواطن القوة: القدرة على تقديم أداء شبه مثالي في كل مرة</li>
            </ul>
            <h3>نقاط القوة تشمل:</h3>
            <ul>
                <li>الأمور التي يجيدها الشخص بالطبيعة</li>
                <li>أنشطة لديك قدرة عالية للقيام بها</li>
                <li>الأنشطة التي تؤديها علي نحو جيد</li>
                <li>الأنشطة التي لا تجدها صعبة</li>
                <li>الأنشطة التي عادة ما تتفوق بها</li>
            </ul>""",
            learning_outcome_id=outcome_s2.id,
            order=1
        ),
        Lesson(
            title="أسئلة اكتشاف الكنوز",
            content="""<h2>أسئلة اكتشاف الكنوز (نقاط القوة)</h2>
            <p>للعثور على نقاط قوتك المخفية، أجب على الأسئلة التالية:</p>
            <ol>
                <li>ما أكثر شئ تجيد فعله دائماً؟</li>
                <li>ما الذي تجيد فعله في وقت الفراغ والعطلات والاجازات؟</li>
                <li>ما الذي يجعلك تشعر بالسعادة أو الرضا أو الفخر عندما تعمله؟</li>
                <li>ما الذي حينما تعمله يشيد بك الاخرون؟</li>
                <li>ما الأمور التي يسهل عليك أدائها بينما هي صعبة علي الآخرين؟</li>
                <li>ما الأمور التي يسهل عليك تعلمها بسرعة؟</li>
                <li>ما الذي تفعله ولا تهتم به بمرور الوقت؟</li>
                <li>ما الذي تحبه في نفسك؟</li>
                <li>ما الذي يميزك بين زملائك؟</li>
                <li>ما الفعل الذي لا تمل من فعله مهما كان عدد المرات؟</li>
            </ol>""",
            learning_outcome_id=outcome_s2.id,
            order=2
        ),
        Lesson(
            title="اكتشاف نقاط القوة من الآخرين",
            content="""<h2>اكتشاف نقاط القوة من الآخرين</h2>
            <p>يمكن اكتشاف نقاط القوة من خلال مصادر متعددة:</p>
            <h3>1. من الأهل:</h3>
            <p>كتابة خطاب لأحد أفراد الأسرة يطلب منه معرفة نقاط القوة لديك</p>
            <h3>2. من المعلم/الميسر:</h3>
            <p>طلب رأيه في نقاط قوتك ومهاراتك</p>
            <h3>3. من المشرف:</h3>
            <p>الحصول على ملاحظاته حول قدراتك</p>
            <h3>4. من الأصدقاء:</h3>
            <p>معرفة كيف يراك أصدقاؤك وما يميزك عندهم</p>
            <h3>5. من العروض التقديمية:</h3>
            <p>ملاحظة ردود فعل الآخرين عند تقديم مهاراتك</p>""",
            learning_outcome_id=outcome_s2.id,
            order=3
        ),
        Lesson(
            title="نافذة جوهاري للتقييم الذاتي",
            content="""<h2>نافذة جوهاري للتقييم الذاتي</h2>
            <p>نافذة جوهاري هي أداة لتقييم الذات تسمى أربعة أقسام:</p>
            <h3>1. المنطقة المنفتحة:</h3>
            <p>الخصائص التي يعرفها الفرد عن ذاته ويعرفها عنه الآخرون</p>
            <h3>2. المنطقة العمياء:</h3>
            <p>الخصائص التي يجهلها الفرد عن ذاته ولكن يعرفها الآخرون</p>
            <h3>3. المنطقة المخفية (قناع):</h3>
            <p>الخصائص التي يعرفها الفرد عن ذاته لكنه يخفيها عن الآخرين</p>
            <h3>4. المنطقة المجهولة:</h3>
            <p>الخصائص الغير معروفة للفرد ولا يعرفها الآخرون</p>
            <h3>كيف نوسع المنطقة المنفتحة؟</h3>
            <ul>
                <li>التأمل الذاتي لاستكشاف ما لا نعرفه عن أنفسنا</li>
                <li>سؤال الآخرين عما يعرفونه عنا</li>
                <li>الالتفات إلى ما يحدث خلال المواقف المختلفة</li>
            </ul>""",
            learning_outcome_id=outcome_s2.id,
            order=4
        ),
        Lesson(
            title="جوهرة نقاط القوة",
            content="""<h2>جوهرة نقاط القوة</h2>
            <p>جوهرة نقاط القوة هي ترتيب أهم 6 نقاط قوة لديك بناءً على:</p>
            <ol>
                <li>التكرار: عدد المرات التي ذكرتها من مصادر مختلفة</li>
                <li>الوضوح: مدى تأكدك من امتلاكك لهذه النقطة</li>
            </ol>
            <h3>مستويات الجوهرة:</h3>
            <ul>
                <li><strong>المستوى الأول (القمة):</strong> أقوى نقطة قوة</li>
                <li><strong>المستوى الثاني:</strong> نقطة قوة واضحة</li>
                <li><strong>المستوى الثالث:</strong> نقطة قوة متوسطة</li>
                <li><strong>المستوى الرابع:</strong> نقطة قوة أقل</li>
                <li><strong>المستوى الخامس:</strong> نقطة قوة منخفضة</li>
                <li><strong>المستوى السادس:</strong> آخر نقطة قوة</li>
            </ul>
            <p><strong>ملاحظة:</strong> هذا الترتيب ليس ثابتاً، فهو عملية مستمرة مدى حياة الفرد.</p>""",
            learning_outcome_id=outcome_s2.id,
            order=5
        )
    ]
    
    for lesson in lessons_s2:
        lesson.unit_id = self_dev_unit_id
        existing = Lesson.query.filter_by(title=lesson.title).first()
        if not existing:
            db.session.add(lesson)
    db.session.commit()

    # --- دروس مخرج 3: التخطيط لتطوير الذات ---
    lessons_s3 = [
        Lesson(
            title="الأمنية والهدف",
            content="""<h2>الأمنية والهدف</h2>
            <h3>الفرق بين الأمنية والهدف:</h3>
            <ul>
                <li><strong>الأمنية:</strong> نهاية مرجوة غير محددة التفاصيل</li>
                <li><strong>الهدف:</strong> نهاية مرجوة محددة التفاصيل</li>
            </ul>
            <h3>أمثلة:</h3>
            <table border="1">
                <tr><th>الأمنية</th><th>الهدف</th></tr>
                <tr><td>أريد أن أصبح غنياً</td><td>سأوفر 5000 جنيهاً في خلال 6 أشهر</td></tr>
                <tr><td>أريد الحصول على وظيفة</td><td>سأقدم على 3 وظائف خلال الشهر القادم</td></tr>
                <tr><td>أريد تعلم لغة جديدة</td><td>سأتعلم 50 كلمة إنجليزية جديدة كل أسبوع</td></tr>
            </table>""",
            learning_outcome_id=outcome_s3.id,
            order=1
        ),
        Lesson(
            title="مواصفات الهدف الذكي",
            content="""<h2>مواصفات الهدف الذكي SMART</h2>
            <p>الهدف الذكي هو هدف يستوفي المعايير التالية:</p>
            <ol>
                <li><strong>S - محدد (Specific):</strong> واضح ومحدد</li>
                <li><strong>M - قابل للقياس (Measurable):</strong> يمكن قياسه</li>
                <li><strong>A - قابل للتحقيق (Achievable):</strong> واقعي ويمكن تحقيقه</li>
                <li><strong>R - ذا صلة (Relevant):</strong> مرتبط بأهدافك العامة</li>
                <li><strong>T - محدد بزمن (Time-bound):</strong> له تاريخ نهائي</li>
            </ol>
            <h3>مثال:</h3>
            <p><strong>غير ذكي:</strong> أريد تحسين مهاراتي في اللغة الإنجليزية</p>
            <p><strong>ذكي:</strong> سأقوم بحضور دورة لغة إنجليزية مدة 3 أشهر وتحقيق درجة 80% في الاختبار النهائي</p>""",
            learning_outcome_id=outcome_s3.id,
            order=2
        ),
        Lesson(
            title="التحليل الرباعي SWOT",
            content="""<h2>التحليل الرباعي SWOT</h2>
            <p>أداة لتخطيط التطوير الذاتي:</p>
            <h3>S - نقاط القوة (Strengths):</h3>
            <ul>
                <li>ما الذي تجيده بشكل جيد؟</li>
                <li>ما مواهبك الفريدة؟</li>
                <li>ما الموارد المتاحة لك؟</li>
            </ul>
            <h3>W - نقاط الضعف (Weaknesses):</h3>
            <ul>
                <li>ما المهارات التي تحتاج تطوير؟</li>
                <li>ما العوائق التي تواجهك؟</li>
            </ul>
            <h3>O - الفرص (Opportunities):</h3>
            <ul>
                <li>ما الفرص المتاحة في السوق؟</li>
                <li>ما التطورات في مجالك؟</li>
            </ul>
            <h3>T - التهديدات (Threats):</h3>
            <ul>
                <li>ما المنافسة في مجال عملك؟</li>
                <li>ما التحديات المتوقعة؟</li>
            </ul>""",
            learning_outcome_id=outcome_s3.id,
            order=3
        ),
        Lesson(
            title="تصميم خطة التطوير الذاتي",
            content="""<h2>تصميم خطة التطوير الذاتي</h2>
            <p>خطوات وضع خطة التطوير الذاتي:</p>
            <ol>
                <li><strong>تحديد الهدف:</strong> اكتب هدفك بوضوح</li>
                <li><strong>التحليل الرباعي:</strong> حدد نقاط قوتك وضعفك والفرص والتهديدات</li>
                <li><strong>تحديد الإجراءات:</strong> ما الخطوات التي ستتخذها؟</li>
                <li><strong>تحديد الموارد:</strong> ما الذي تحتاجه لتحقيق هدفك؟</li>
                <li><strong>تحديد الجدول:</strong> متى ستبدأ ومتى ستنتهي؟</li>
                <li><strong>المتابعة:</strong> كيف ستتابع تقدمك؟</li>
            </ol>
            <h3>نصائح:</h3>
            <ul>
                <li>ابدأ بخطوات صغيرة</li>
                <li>كن واقعياً في توقعاتك</li>
                <li>راجع خطتك بانتظام</li>
                <li>لا تستسلم للصعوبات</li>
            </ul>""",
            learning_outcome_id=outcome_s3.id,
            order=4
        )
    ]
    
    for lesson in lessons_s3:
        lesson.unit_id = self_dev_unit_id
        existing = Lesson.query.filter_by(title=lesson.title).first()
        if not existing:
            db.session.add(lesson)
    db.session.commit()

    # --- دروس مخرج 4: مهارات المستقبل ---
    lessons_s4 = [
        Lesson(
            title="المهارات المطلوبة في سوق العمل",
            content="""<h2>المهارات المطلوبة في سوق العمل</h2>
            <h3>المهارات الأساسية:</h3>
            <ul>
                <li>التواصل الفعال</li>
                <li>العمل الجماعي</li>
                <li>حل المشكلات</li>
                <li>التفكير النقدي</li>
                <li>إدارة الوقت</li>
                <li>التكيف مع التغيير</li>
            </ul>
            <h3>المهارات الحياتية:</h3>
            <ul>
                <li>القيادة</li>
                <li>الإبداع</li>
                <li>التعلم المستمر</li>
                <li>التعاطف</li>
                <li>الصبر</li>
                <li>المرونة</li>
            </ul>""",
            learning_outcome_id=outcome_s4.id,
            order=1
        ),
        Lesson(
            title="مواصفات السيرة الذاتية الاحترافية",
            content="""<h2>مواصفات السيرة الذاتية الاحترافية</h2>
            <h3>عناصر السيرة الذاتية المميزة:</h3>
            <ol>
                <li><strong>الوضوح:</strong> استخدام لغة بسيطة وواضحة</li>
                <li><strong>التركيز:</strong> إبراز المهارات والخبرات ذات الصلة</li>
                <li><strong>التنسيق:</strong> استخدام تنسيق متسق ومنظم</li>
                <li><strong>الإيجاز:</strong> عدم التكرار والطول الزائد</li>
                <li><strong>الدقة:</strong> التدقيق الإملائي والنحوي</li>
            </ol>
            <h3>الأخطاء الشائعة:</h3>
            <ul>
                <li>استخدام نفس السيرة لكل وظيفة</li>
                <li>الإفراط في المعلومات الشخصية</li>
                <li>عدم ذكر الإنجازات</li>
                <li>الكتابة بخطأ إملائي</li>
            </ul>""",
            learning_outcome_id=outcome_s4.id,
            order=2
        ),
        Lesson(
            title="مهارات المستقبل",
            content="""<h2>مهارات المستقبل</h2>
            <h3>1. الإبداعية:</h3>
            <p>القدرة على ابتكار أشياء جديدة والتفكير بطرق مبتكرة</p>
            <h3>2. محو الأمية الرقمية:</h3>
            <p>القدرة على استخدام التكنولوجيا بفعالية</p>
            <h3>3. الذكاء العاطفي:</h3>
            <p>القدرة على فهم وإدارة المشاعر</p>
            <h3>4. التفكير التحليلي:</h3>
            <p>القدرة على تحليل البيانات واتخاذ قرارات مدروسة</p>
            <h3>5. مهارات التواصل:</h3>
            <p>القدرة على التواصل بفعالية مع الآخرين</p>
            <h3>6. المهارات القيادية:</h3>
            <p>القدرة على قيادة وإلهام الآخرين</p>
            <h3>7. التعددية والذكاء الثقافي:</h3>
            <p>القدرة على التعامل مع ثقافات مختلفة</p>
            <h3>8. التعلم المستمر:</h3>
            <p>الرغبة في التعلم طوال الحياة</p>""",
            learning_outcome_id=outcome_s4.id,
            order=3
        ),
        Lesson(
            title="التقييم الذاتي المستمر",
            content="""<h2>التقييم الذاتي المستمر</h2>
            <h3>أهمية التقييم الذاتي:</h3>
            <ul>
                <li>تحديد ما تمتلكه من مهارات وإمكانيات</li>
                <li>تحديد النقاط التي تحتاج تحسين</li>
                <li>اتخاذ قرارات صحيحة بشأن تطوير الذات</li>
                <li>تحسين العلاقات مع الآخرين</li>
                <li>زيادة الثقة بالنفس</li>
            </ul>
            <h3>أساليب التقييم الذاتي:</h3>
            <ol>
                <li>التأمل الذاتي</li>
                <li>سؤال الآخرين عن آرائهم</li>
                <li>ملاحظة ردود فعل الآخرين</li>
                <li>تحليل المواقف المختلفة</li>
                <li>استخدام أدوات التقييم المعتمدة</li>
            </ol>
            <h3>نصائح للتقييم الفعال:</h3>
            <ul>
                <li>كن صادقاً مع نفسك</li>
                <li>قيّم نفسك بانتظام</li>
                <li>وثّق نتائج تقييمك</li>
                <li>ضع خطة تحسين بناءً على النتائج</li>
            </ul>""",
            learning_outcome_id=outcome_s4.id,
            order=4
        )
    ]
    
    for lesson in lessons_s4:
        lesson.unit_id = self_dev_unit_id
        existing = Lesson.query.filter_by(title=lesson.title).first()
        if not existing:
            db.session.add(lesson)
    db.session.commit()

    # ==================== أسئلة الاختبارات ====================
    
    # أسئلة مخرج 1
    questions_s1 = [
        Question(
            lesson_id=Lesson.query.filter_by(title="مفهوم التطوير الذاتي").first().id if Lesson.query.filter_by(title="مفهوم التطوير الذاتي").first() else None,
            question_text="ما هو مفهوم التطوير الذاتي؟",
            options='{"أ":"السعي وراء تطوير النفس وتحسين القدرات","ب":"الحصول على وظيفة","ج":"الدراسة في الجامعة","د":"الترفيه عن النفس"}',
            correct_answer="أ"
        ),
        Question(
            lesson_id=Lesson.query.filter_by(title="مفهوم التطوير الذاتي").first().id if Lesson.query.filter_by(title="مفهوم التطوير الذاتي").first() else None,
            question_text="أي مما يلي ليس من أساليب تطوير الذات؟",
            options='{"أ":"الطموح الشخصي","ب":"القراءة","ج":"الخمول","د":"تعلم مهارات التواصل"}',
            correct_answer="ج"
        ),
        Question(
            lesson_id=Lesson.query.filter_by(title="أهمية التطوير الذاتي").first().id if Lesson.query.filter_by(title="أهمية التطوير الذاتي").first() else None,
            question_text="ما أهمية التطوير الذاتي؟",
            options='{"أ":"تحقيق الأهداف فقط","ب":"تحسين التواصل والقدرات","ج":"الاعتماد على الآخرين","د":"تضييع الوقت"}',
            correct_answer="ب"
        ),
        Question(
            lesson_id=Lesson.query.filter_by(title="الهدف من التطوير الذاتي").first().id if Lesson.query.filter_by(title="الهدف من التطوير الذاتي").first() else None,
            question_text="ما هدف التطوير الذاتي؟",
            options='{"أ":"إضاعة الوقت","ب":"تحقيق الأهداف وتحسين الذات","ج":"العمل دون هدف","د":"الابتعاد عن الناس"}',
            correct_answer="ب"
        )
    ]
    
    for q in questions_s1:
        if q.lesson_id:
            existing = Question.query.filter_by(question_text=q.question_text).first()
            if not existing:
                db.session.add(q)
    
    db.session.commit()

    # أسئلة مخرج 2
    questions_s2 = [
        Question(
            lesson_id=Lesson.query.filter_by(title="مفهوم نقاط القوة").first().id if Lesson.query.filter_by(title="مفهوم نقاط القوة").first() else None,
            question_text="ما معادلة نقاط القوة؟",
            options='{"أ":"الموهبة × التدريب = مواطن قوة","ب":"المال × الوقت = نجاح","ج":"الدراسة × الترفيه = توازن","د":"العمل × الراحة = سعادة"}',
            correct_answer="أ"
        ),
        Question(
            lesson_id=Lesson.query.filter_by(title="أسئلة اكتشاف الكنوز").first().id if Lesson.query.filter_by(title="أسئلة اكتشاف الكنوز").first() else None,
            question_text="من أسئلة اكتشاف نقاط القوة:",
            options='{"أ":"ما الذي تكره فعله؟","ب":"ما أكثر شيء تجيد فعله دائماً؟","ج":"ما الذي يخيفك؟","د":"ما الذي يضمن نجاحك؟"}',
            correct_answer="ب"
        ),
        Question(
            lesson_id=Lesson.query.filter_by(title="نافذة جوهاري للتقييم الذاتي").first().id if Lesson.query.filter_by(title="نافذة جوهاري للتقييم الذاتي").first() else None,
            question_text="ما هي المنطقة المنفتحة في نافذة جوهاري؟",
            options='{"أ":"ما لا يعرفه أحد عنا","ب":"ما نخفيه عن الآخرين","ج":"ما نعرفه عن أنفسنا والآخرون يعرفونه","د":"ما يجهله الجميع"}',
            correct_answer="ج"
        )
    ]
    
    for q in questions_s2:
        if q.lesson_id:
            existing = Question.query.filter_by(question_text=q.question_text).first()
            if not existing:
                db.session.add(q)
    
    db.session.commit()

    # أسئلة مخرج 3
    questions_s3 = [
        Question(
            lesson_id=Lesson.query.filter_by(title="الأمنية والهدف").first().id if Lesson.query.filter_by(title="الأمنية والهدف").first() else None,
            question_text="ما الفرق بين الأمنية والهدف؟",
            options='{"أ":"لا يوجد فرق","ب":"الأمنية محددة التفاصيل والهدف غير محدد","ج":"الأمنية غير محددة التفاصيل والهدف محدد","د":"كلاهما نفس الشيء"}',
            correct_answer="ج"
        ),
        Question(
            lesson_id=Lesson.query.filter_by(title="مواصفات الهدف الذكي").first().id if Lesson.query.filter_by(title="مواصفات الهدف الذكي").first() else None,
            question_text="ماذا يعني الحرف S في هدف SMART؟",
            options='{"أ":"قابل للقياس","ب":"محدود بزمن","ج":"محدد","د":"قابل للتحقيق"}',
            correct_answer="ج"
        ),
        Question(
            lesson_id=Lesson.query.filter_by(title="التحليل الرباعي SWOT").first().id if Lesson.query.filter_by(title="التحليل الرباعي SWOT").first() else None,
            question_text="ماذا يعني الحرف S في SWOT؟",
            options='{"أ":"نقاط الضعف","ب":"الفرص","ج":"نقاط القوة","د":"التهديدات"}',
            correct_answer="ج"
        )
    ]
    
    for q in questions_s3:
        if q.lesson_id:
            existing = Question.query.filter_by(question_text=q.question_text).first()
            if not existing:
                db.session.add(q)
    
    db.session.commit()

    # أسئلة مخرج 4
    questions_s4 = [
        Question(
            lesson_id=Lesson.query.filter_by(title="المهارات المطلوبة في سوق العمل").first().id if Lesson.query.filter_by(title="المهارات المطلوبة في سوق العمل").first() else None,
            question_text="أي مما يلي مهارة أساسية مطلوبة في سوق العمل؟",
            options='{"أ":"الخمول","ب":"التواصل الفعال","ج":"الانطوائية","د":"التأخر"}',
            correct_answer="ب"
        ),
        Question(
            lesson_id=Lesson.query.filter_by(title="مهارات المستقبل").first().id if Lesson.query.filter_by(title="مهارات المستقبل").first() else None,
            question_text="أي مما يلي من مهارات المستقبل؟",
            options='{"أ":"محو الأمية","ب":"الذكاء الاصطناعي","ج":"الخمول","د":"الجمود"}',
            correct_answer="ب"
        ),
        Question(
            lesson_id=Lesson.query.filter_by(title="التقييم الذاتي المستمر").first().id if Lesson.query.filter_by(title="التقييم الذاتي المستمر").first() else None,
            question_text="لماذا التقييم الذاتي مهم؟",
            options='{"أ":"لإضاعة الوقت","ب":"لأخذ آراء الآخرين","ج":"لتحديد نقاط القوة والضعف","د":"لإثبات تفوقك"}',
            correct_answer="ج"
        )
    ]
    
    for q in questions_s4:
        if q.lesson_id:
            existing = Question.query.filter_by(question_text=q.question_text).first()
            if not existing:
                db.session.add(q)
    
    db.session.commit()

    # ==================== معايير التقييم ====================
    
    # معايير مخرج 1
    criteria_s1 = [
        EvaluationCriterion(learning_outcome_id=outcome_s1.id, criterion="يعرف مفهوم التطوير الذاتي", max_score=2),
        EvaluationCriterion(learning_outcome_id=outcome_s1.id, criterion="يعدد أهمية التطوير الذاتي", max_score=2),
        EvaluationCriterion(learning_outcome_id=outcome_s1.id, criterion="يحدد أهداف التطوير الذاتي", max_score=2),
        EvaluationCriterion(learning_outcome_id=outcome_s1.id, criterion="يعدد أساليب تطوير الذات", max_score=2),
        EvaluationCriterion(learning_outcome_id=outcome_s1.id, criterion="يفهم مكونات السيرة الذاتية", max_score=2)
    ]
    
    for criterion in criteria_s1:
        existing = EvaluationCriterion.query.filter_by(criterion=criterion.criterion).first()
        if not existing:
            db.session.add(criterion)
    
    db.session.commit()

    # معايير مخرج 2
    criteria_s2 = [
        EvaluationCriterion(learning_outcome_id=outcome_s2.id, criterion="يعرف مفهوم نقاط القوة", max_score=2),
        EvaluationCriterion(learning_outcome_id=outcome_s2.id, criterion="يستخدم أسئلة اكتشاف الكنوز", max_score=2),
        EvaluationCriterion(learning_outcome_id=outcome_s2.id, criterion="يكشف نقاط القوة من الآخرين", max_score=2),
        EvaluationCriterion(learning_outcome_id=outcome_s2.id, criterion="يفهم نافذة جوهاري", max_score=2),
        EvaluationCriterion(learning_outcome_id=outcome_s2.id, criterion="يحدد جوهرة نقاط قوته", max_score=2)
    ]
    
    for criterion in criteria_s2:
        existing = EvaluationCriterion.query.filter_by(criterion=criterion.criterion).first()
        if not existing:
            db.session.add(criterion)
    
    db.session.commit()

    # معايير مخرج 3
    criteria_s3 = [
        EvaluationCriterion(learning_outcome_id=outcome_s3.id, criterion="يفرق بين الأمنية والهدف", max_score=2),
        EvaluationCriterion(learning_outcome_id=outcome_s3.id, criterion="يحدد مواصفات الهدف الذكي", max_score=2),
        EvaluationCriterion(learning_outcome_id=outcome_s3.id, criterion="يطبق التحليل الرباعي SWOT", max_score=3),
        EvaluationCriterion(learning_outcome_id=outcome_s3.id, criterion="يصمم خطة تطوير ذاتي", max_score=3)
    ]
    
    for criterion in criteria_s3:
        existing = EvaluationCriterion.query.filter_by(criterion=criterion.criterion).first()
        if not existing:
            db.session.add(criterion)
    
    db.session.commit()

    # معايير مخرج 4
    criteria_s4 = [
        EvaluationCriterion(learning_outcome_id=outcome_s4.id, criterion="يحدد مهارات سوق العمل", max_score=2),
        EvaluationCriterion(learning_outcome_id=outcome_s4.id, criterion="يكتب سيرة ذاتية احترافية", max_score=3),
        EvaluationCriterion(learning_outcome_id=outcome_s4.id, criterion="يعدد مهارات المستقبل", max_score=2),
        EvaluationCriterion(learning_outcome_id=outcome_s4.id, criterion="يقوم بالتقييم الذاتي", max_score=2)
    ]
    
    for criterion in criteria_s4:
        existing = EvaluationCriterion.query.filter_by(criterion=criterion.criterion).first()
        if not existing:
            db.session.add(criterion)
    
    db.session.commit()


# ==================== الصفحة الرئيسية وتسجيل الدخول ====================

@app.route('/')
def index():
    """الصفحة الرئيسية - توجيه للصفحة المناسبة"""
    # إذا كان هناك مستخدم مسجل، توجه للوحة التحكم المناسبة
    if 'teacher_id' in session:
        return redirect(url_for('teacher_dashboard'))
    if 'student_id' in session:
        return redirect(url_for('student_dashboard'))
    # وإلا وجه لصفحة تسجيل الدخول
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """صفحة تسجيل الدخول الرئيسية"""
    if request.method == 'POST':
        user_type = request.form.get('user_type')
        
        if user_type == 'student':
            # تسجيل دخول الطالب
            code = request.form.get('student_code')
            student = Student.query.filter_by(student_id=code).first()
            if student:
                session['student_id'] = student.id
                session['student_name'] = student.name
                flash(f'مرحباً {student.name}!', 'success')
                return redirect(url_for('student_dashboard'))
            else:
                flash('الكود غير صحيح، يرجى المحاولة مرة أخرى', 'danger')
        
        elif user_type == 'teacher':
            # تسجيل دخول المعلم
            username = request.form.get('teacher_username')
            password = request.form.get('teacher_password')
            teacher = Teacher.query.filter_by(username=username, password=password).first()
            if teacher:
                session['teacher_id'] = teacher.id
                session['teacher_name'] = teacher.name
                flash(f'مرحباً أستاذ {teacher.name}!', 'success')
                return redirect(url_for('teacher_dashboard'))
            else:
                flash('اسم المستخدم أو كلمة المرور غير صحيحة', 'danger')
    
    return render_template('login.html')

# ==================== لوحة تحكم المعلم ====================

@app.route('/teacher/update_name', methods=['POST'])
def update_teacher_name():
    if 'teacher_id' not in session:
        return redirect(url_for('login'))
    
    new_name = request.form.get('name')
    if new_name:
        teacher = Teacher.query.get(session['teacher_id'])
        if teacher:
            teacher.name = new_name
            db.session.commit()
            session['teacher_name'] = new_name
            flash('تم تحديث الاسم بنجاح', 'success')
    
    return redirect(url_for('teacher_dashboard'))

@app.route('/teacher_dashboard')
def teacher_dashboard():
    """لوحة تحكم المعلم المقيم"""
    if 'teacher_id' not in session:
        flash('يرجى تسجيل الدخول أولاً', 'warning')
        return redirect(url_for('login'))
    
    # إحصائيات عامة
    total_students = Student.query.count()
    outcomes = LearningOutcome.query.all()
    students = Student.query.all()
    
    # حساب تقدم كل طالب
    student_stats = []
    for student in students:
        stats = {
            'student': student,
            'completed_lessons': 0,
            'total_lessons': 0,
            'passed_outcomes': 0,
            'total_outcomes': len(outcomes)
        }
        
        # حساب الدروس المكتملة
        for outcome in outcomes:
            lessons = Lesson.query.filter_by(learning_outcome_id=outcome.id).all()
            stats['total_lessons'] += len(lessons)
            for lesson in lessons:
                progress = LessonProgress.query.filter_by(
                    student_id=student.id,
                    lesson_id=lesson.id,
                    completed=True
                ).first()
                if progress:
                    stats['completed_lessons'] += 1
        
        # حساب المخرجات المجتازة
        outcome_progress = OutcomeProgress.query.filter_by(
            student_id=student.id,
            passed=True
        ).all()
        stats['passed_outcomes'] = len(outcome_progress)
        
        student_stats.append(stats)
    
    return render_template('teacher_dashboard.html', 
                         students=student_stats,
                         outcomes=outcomes,
                         total_students=total_students)

@app.route('/teacher_students', methods=['GET', 'POST'])
def teacher_students():
    """إدارة الطلاب - من لوحة المعلم"""
    if 'teacher_id' not in session:
        flash('يرجى تسجيل الدخول أولاً', 'warning')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        name = request.form.get('name')
        student_id = request.form.get('student_id')
        phone = request.form.get('phone')
        
        # التحقق من عدم وجود الكود مسبقاً
        existing = Student.query.filter_by(student_id=student_id).first()
        if existing:
            flash('هذا الكود مسجل بالفعل لطالب آخر', 'danger')
        else:
            new_student = Student(name=name, student_id=student_id, phone=phone)
            db.session.add(new_student)
            db.session.commit()
            flash('تم إضافة الطالب بنجاح', 'success')
    
    students_list = Student.query.all()
    return render_template('teacher_students.html', students=students_list)

@app.route('/teacher_edit_student/<int:student_id>', methods=['GET', 'POST'])
def teacher_edit_student(student_id):
    """تعديل بيانات الطالب"""
    if 'teacher_id' not in session:
        flash('يرجى تسجيل الدخول أولاً', 'warning')
        return redirect(url_for('login'))
    
    student = Student.query.get_or_404(student_id)
    
    if request.method == 'POST':
        student.name = request.form.get('name')
        student.phone = request.form.get('phone')
        new_student_id = request.form.get('student_id')
        
        # التحقق من الكود الجديد
        existing = Student.query.filter_by(student_id=new_student_id).first()
        if existing and existing.id != student.id:
            flash('هذا الكود مسجل بالفعل لطالب آخر', 'danger')
        else:
            student.student_id = new_student_id
            db.session.commit()
            flash('تم تعديل بيانات الطالب بنجاح', 'success')
            return redirect(url_for('teacher_students'))
    
    return render_template('teacher_edit_student.html', student=student)

@app.route('/teacher_delete_student/<int:student_id>')
def teacher_delete_student(student_id):
    """حذف الطالب"""
    if 'teacher_id' not in session:
        flash('يرجى تسجيل الدخول أولاً', 'warning')
        return redirect(url_for('login'))
    
    student = Student.query.get_or_404(student_id)
    
    # حذف التقييمات والتقدم أولاً
    Evaluation.query.filter_by(student_id=student_id).delete()
    LessonProgress.query.filter_by(student_id=student_id).delete()
    OutcomeProgress.query.filter_by(student_id=student_id).delete()
    db.session.delete(student)
    db.session.commit()
    
    flash('تم حذف الطالب بنجاح', 'success')
    return redirect(url_for('teacher_students'))

@app.route('/teacher_outcomes', methods=['GET', 'POST'])
def teacher_outcomes():
    """إدارة مخرجات التعلم وتواريخها"""
    if 'teacher_id' not in session:
        flash('يرجى تسجيل الدخول أولاً', 'warning')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        outcome_id = request.form.get('outcome_id')
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        
        outcome = LearningOutcome.query.get(outcome_id)
        if outcome:
            if start_date:
                outcome.start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            if end_date:
                outcome.end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            db.session.commit()
            flash('تم تحديث تواريخ المخرج بنجاح', 'success')
    
    outcomes = LearningOutcome.query.all()
    return render_template('teacher_outcomes.html', outcomes=outcomes)

@app.route('/teacher_student_progress/<int:student_id>')
def teacher_student_progress(student_id):
    """تقدم طالب معين"""
    if 'teacher_id' not in session:
        flash('يرجى تسجيل الدخول أولاً', 'warning')
        return redirect(url_for('login'))
    
    student = Student.query.get_or_404(student_id)
    outcomes = LearningOutcome.query.all()
    
    # جلب تقدم الطالب في كل مخرج
    outcome_details = []
    for outcome in outcomes:
        # جلب التقييمات
        evaluations = Evaluation.query.filter_by(
            student_id=student_id,
            learning_outcome_id=outcome.id
        ).all()
        
        # حساب الدرجة
        total_score = sum([e.score for e in evaluations])
        max_score = sum([EvaluationCriterion.query.get(e.criterion_id).max_score for e in evaluations])
        percentage = (total_score / max_score * 100) if max_score > 0 else 0
        
        # جلب تقدم المخرج
        outcome_progress = OutcomeProgress.query.filter_by(
            student_id=student_id,
            learning_outcome_id=outcome.id
        ).first()
        
        # جلب الدروس
        lessons = Lesson.query.filter_by(learning_outcome_id=outcome.id).order_by(Lesson.order).all()
        lesson_details = []
        for lesson in lessons:
            progress = LessonProgress.query.filter_by(
                student_id=student_id,
                lesson_id=lesson.id
            ).first()
            lesson_details.append({
                'lesson': lesson,
                'completed': progress.completed if progress else False,
                'quiz_completed': progress.quiz_completed if progress else False,
                'quiz_score': progress.quiz_score if progress else None
            })
        
        outcome_details.append({
            'outcome': outcome,
            'lessons': lesson_details,
            'total_score': total_score,
            'max_score': max_score,
            'percentage': percentage,
            'passed': outcome_progress.passed if outcome_progress else False,
            'attempts': outcome_progress.attempts if outcome_progress else 0,
            'second_attempt_used': outcome_progress.second_attempt_used if outcome_progress else False
        })
    
    return render_template('teacher_student_progress.html', 
                         student=student, 
                         outcomes=outcome_details)

@app.route('/teacher_evaluate/<int:student_id>/<int:outcome_id>', methods=['GET', 'POST'])
def teacher_evaluate(student_id, outcome_id):
    """تقييم الطالب على مخرج معين"""
    if 'teacher_id' not in session:
        flash('يرجى تسجيل الدخول أولاً', 'warning')
        return redirect(url_for('login'))
    
    student = Student.query.get_or_404(student_id)
    outcome = LearningOutcome.query.get_or_404(outcome_id)
    criteria = EvaluationCriterion.query.filter_by(learning_outcome_id=outcome_id).all()
    
    # حذف التقييمات السابقة لهذا المخرج
    if request.method == 'POST':
        # حذف التقييمات القديمة
        Evaluation.query.filter_by(
            student_id=student_id,
            learning_outcome_id=outcome_id
        ).delete()
        
        # حذف تقدم المخرج القديم
        OutcomeProgress.query.filter_by(
            student_id=student_id,
            learning_outcome_id=outcome_id
        ).delete()
        
        db.session.commit()
        
        # حساب الدرجة الإجمالية
        total_score = 0
        max_score = 0
        
        for criterion in criteria:
            score = request.form.get(f'score_{criterion.id}')
            notes = request.form.get(f'notes_{criterion.id}')
            score_value = float(score) if score else 0
            total_score += score_value
            max_score += criterion.max_score
            
            evaluation = Evaluation(
                student_id=student_id,
                learning_outcome_id=outcome_id,
                criterion_id=criterion.id,
                score=score_value,
                evaluator_name=session.get('teacher_name'),
                notes=notes
            )
            db.session.add(evaluation)
        
        # تحديد ما إذا اجتاز الطالب (60% كحد أدنى)
        passed = (total_score / max_score * 100) >= 60 if max_score > 0 else False
        
        # البحث عن تقدم المخرج
        outcome_progress = OutcomeProgress.query.filter_by(
            student_id=student_id,
            learning_outcome_id=outcome_id
        ).first()
        
        if outcome_progress:
            # تحديث التقدم existing
            outcome_progress.attempts += 1
            outcome_progress.passed = passed
            outcome_progress.final_score = (total_score / max_score * 100) if max_score > 0 else 0
            outcome_progress.evaluated_at = datetime.utcnow()
            
            # إذا لم يجتز وأول مرة وأdux الوقت
            if not passed and outcome_progress.attempts == 1 and outcome.end_date:
                # تاريخ الفرصة الثانية = أسبوع من تاريخ نهاية المخرج
                outcome_progress.second_attempt_date = outcome.end_date + timedelta(days=7)
        else:
            # إنشاء تقدم جديد
            outcome_progress = OutcomeProgress(
                student_id=student_id,
                learning_outcome_id=outcome_id,
                passed=passed,
                attempts=1,
                first_attempt_date=datetime.utcnow(),
                final_score=(total_score / max_score * 100) if max_score > 0 else 0,
                evaluated_at=datetime.utcnow()
            )
            # تاريخ الفرصة الثانية = أسبوع من تاريخ نهاية المخرج
            if outcome.end_date:
                outcome_progress.second_attempt_date = outcome.end_date + timedelta(days=7)
            db.session.add(outcome_progress)
        
        db.session.commit()
        
        if passed:
            flash(f'تم تقييم الطالب بنجاح - اجتاز المخرج!', 'success')
        else:
            flash(f'تم تقييم الطالب بنجاح - لم يجتز. الفرصة الثانية متاحة حتى {outcome_progress.second_attempt_date}', 'warning')
        
        return redirect(url_for('teacher_student_progress', student_id=student_id))
    
    # جلب التقييمات السابقة
    existing_evaluations = Evaluation.query.filter_by(
        student_id=student_id,
        learning_outcome_id=outcome_id
    ).all()
    
    existing_scores = {e.criterion_id: e.score for e in existing_evaluations}
    existing_notes = {e.criterion_id: e.notes for e in existing_evaluations}
    
    return render_template('teacher_evaluate.html', 
                         student=student, 
                         outcome=outcome, 
                         criteria=criteria,
                         existing_scores=existing_scores,
                         existing_notes=existing_notes)

# ==================== صفحة الوحدات ====================

@app.route('/units')
def units():
    """صفحة عرض الوحدات للطالب"""
    if 'student_id' not in session:
        flash('يرجى تسجيل الدخول أولاً', 'warning')
        return redirect(url_for('login'))
    
    student = Student.query.get(session['student_id'])
    
    # جلب جميع الصفوف
    grades = Grade.query.order_by(Grade.grade_number).all()
    
    # هيكل البيانات للعرض
    grades_data = []
    
    for grade in grades:
        semesters = Semester.query.filter_by(grade_id=grade.id).order_by(Semester.semester_number).all()
        semesters_data = []
        
        for semester in semesters:
            units = Unit.query.filter_by(semester_id=semester.id).order_by(Unit.order).all()
            
            # تحديد ما إذا كان الفصل مفتوح أو مقفول
            # الطالب يرى الصف الحالي مفتوح والأصفار السابقة مقفلة
            is_locked = False
            if student.grade_id and student.semester_id:
                if grade.grade_number < student.grade_id:
                    is_locked = True
                elif grade.grade_number == student.grade_id:
                    if semester.semester_number < student.semester_id:
                        is_locked = True
            
            semesters_data.append({
                'semester': semester,
                'units': units,
                'is_locked': is_locked
            })
        
        grades_data.append({
            'grade': grade,
            'semesters': semesters_data
        })
    
    return render_template('units.html', 
                         grades_data=grades_data,
                         student=student)

@app.route('/teacher_units')
def teacher_units():
    """صفحة إدارة الوحدات للمعلم"""
    if 'teacher_id' not in session:
        flash('يرجى تسجيل الدخول أولاً', 'warning')
        return redirect(url_for('login'))
    
    # جلب جميع الصفوف
    grades = Grade.query.order_by(Grade.grade_number).all()
    
    # جلب جميع الفصول
    all_semesters = Semester.query.all()
    
    # هيكل البيانات للعرض
    grades_data = []
    
    for grade in grades:
        semesters = Semester.query.filter_by(grade_id=grade.id).order_by(Semester.semester_number).all()
        semesters_data = []
        
        for semester in semesters:
            units = Unit.query.filter_by(semester_id=semester.id).order_by(Unit.order).all()
            semesters_data.append({
                'semester': semester,
                'units': units
            })
        
        grades_data.append({
            'grade': grade,
            'semesters': semesters_data
        })
    
    return render_template('teacher_units.html', 
                         grades_data=grades_data,
                         all_semesters=all_semesters)

@app.route('/teacher_add_unit', methods=['POST'])
def teacher_add_unit():
    """إضافة وحدة جديدة"""
    if 'teacher_id' not in session:
        flash('يرجى تسجيل الدخول أولاً', 'warning')
        return redirect(url_for('login'))
    
    semester_id = request.form.get('semester_id')
    title = request.form.get('title')
    description = request.form.get('description')
    
    if semester_id and title:
        # الحصول على الترتيب التالي
        max_order = db.session.query(db.func.max(Unit.order)).filter_by(
            semester_id=semester_id
        ).scalar() or 0
        
        new_unit = Unit(
            semester_id=semester_id,
            title=title,
            description=description,
            order=max_order + 1,
            is_active=True
        )
        db.session.add(new_unit)
        db.session.commit()
        flash('تم إضافة الوحدة بنجاح', 'success')
    
    return redirect(url_for('teacher_units'))

@app.route('/teacher_delete_unit/<int:unit_id>')
def teacher_delete_unit(unit_id):
    """حذف وحدة"""
    if 'teacher_id' not in session:
        flash('يرجى تسجيل الدخول أولاً', 'warning')
        return redirect(url_for('login'))
    
    unit = Unit.query.get_or_404(unit_id)
    db.session.delete(unit)
    db.session.commit()
    
    flash('تم حذف الوحدة بنجاح', 'success')
    return redirect(url_for('teacher_units'))

@app.route('/teacher_toggle_unit/<int:unit_id>')
def teacher_toggle_unit(unit_id):
    """تغيير حالة الوحدة (مفعلة/غير مفعلة)"""
    if 'teacher_id' not in session:
        flash('يرجى تسجيل الدخول أولاً', 'warning')
        return redirect(url_for('login'))
    
    unit = Unit.query.get_or_404(unit_id)
    unit.is_active = not unit.is_active
    db.session.commit()
    
    status = 'مفعلة' if unit.is_active else 'غير مفعلة'
    flash(f'تم تغيير حالة الوحدة إلى {status}', 'success')
    
    return redirect(url_for('teacher_units'))

# ==================== تسجيل خروج ====================

@app.route('/logout')
def logout():
    """تسجيل الخروج"""
    session.pop('student_id', None)
    session.pop('student_name', None)
    session.pop('teacher_id', None)
    session.pop('teacher_name', None)
    flash('تم تسجيل الخروج بنجاح', 'info')
    return redirect(url_for('login'))

# ==================== المسارات الأصلية ====================

@app.route('/index')
def index_original():
    """الصفحة الرئيسية"""
    # جلب الوحدات المفعلة
    units = Unit.query.filter_by(is_active=True).order_by(Unit.order).all()
    
    # تجهيز بيانات الوحدات ومخرجاتها
    units_data = []
    for unit in units:
        # جلب الدروس المرتبطة بالوحدة
        lessons = Lesson.query.filter_by(unit_id=unit.id).all()
        
        # استخراج معرفات المخرجات المرتبطة بهذه الدروس
        outcome_ids = set(l.learning_outcome_id for l in lessons if l.learning_outcome_id)
        
        # جلب المخرجات
        if outcome_ids:
            outcomes = LearningOutcome.query.filter(LearningOutcome.id.in_(outcome_ids)).all()
            if outcomes:
                units_data.append({
                    'unit': unit,
                    'outcomes': outcomes
                })
                
    return render_template('index.html', units_data=units_data)

@app.route('/outcome/<int:outcome_id>')
def outcome_detail(outcome_id):
    """تفاصيل مخرج التعلم"""
    outcome = LearningOutcome.query.get_or_404(outcome_id)
    lessons = Lesson.query.filter_by(learning_outcome_id=outcome_id).order_by(Lesson.order).all()
    criteria = EvaluationCriterion.query.filter_by(learning_outcome_id=outcome_id).all()
    return render_template('outcome.html', outcome=outcome, lessons=lessons, criteria=criteria)

@app.route('/lesson/<int:lesson_id>')
def lesson_detail(lesson_id):
    """تفاصيل الدرس"""
    if 'student_id' not in session:
        return redirect(url_for('login'))
        
    lesson = Lesson.query.get_or_404(lesson_id)
    
    # التحقق من إمكانية الوصول (الترتيب التسلسلي)
    access_result = check_lesson_access_logic(lesson.id)
    if not access_result['accessible']:
        flash(access_result['message'], 'warning')
        # توجيه للدرس السابق المتاح أو صفحة الوحدة
        if access_result.get('redirect_to'):
            return redirect(url_for('lesson_detail', lesson_id=access_result['redirect_to']))
        return redirect(url_for('unit_details', unit_id=lesson.unit_id))
        
    experiments = Experiment.query.filter_by(lesson_id=lesson_id).all()
    questions = Question.query.filter_by(lesson_id=lesson_id).all()
    
    # التحقق من حالة الإكمال الحالية
    is_completed = False
    quiz_completed = False
    quiz_score = 0
    
    progress = LessonProgress.query.filter_by(
        student_id=session['student_id'],
        lesson_id=lesson_id
    ).first()
    
    if progress:
        is_completed = progress.completed
        quiz_completed = progress.quiz_completed
        quiz_score = progress.quiz_score
        
    # تحديد الدرس التالي
    next_lesson = None
    unit_lessons = Lesson.query.filter_by(unit_id=lesson.unit_id)\
        .join(LearningOutcome, Lesson.learning_outcome_id == LearningOutcome.id)\
        .order_by(LearningOutcome.id, Lesson.order).all()
    
    try:
        current_index = next(i for i, l in enumerate(unit_lessons) if l.id == lesson_id)
        if current_index + 1 < len(unit_lessons):
            next_lesson = unit_lessons[current_index + 1]
    except StopIteration:
        pass

    return render_template('lesson.html', 
                          lesson=lesson, 
                          experiments=experiments, 
                          questions=questions,
                          is_completed=is_completed,
                          quiz_completed=quiz_completed,
                          quiz_score=quiz_score,
                          next_lesson=next_lesson)

def check_lesson_access_logic(lesson_id):
    """منطق التحقق من الوصول للدرس"""
    if 'student_id' not in session:
        return {'accessible': False, 'message': 'يرجى تسجيل الدخول'}
        
    current_lesson = Lesson.query.get(lesson_id)
    if not current_lesson:
        return {'accessible': False, 'message': 'الدرس غير موجود'}
        
    # جلب جميع دروس الوحدة مرتبة
    # نفترض ترتيب المخرجات ثم ترتيب الدروس
    unit_lessons = Lesson.query.filter_by(unit_id=current_lesson.unit_id)\
        .join(LearningOutcome, Lesson.learning_outcome_id == LearningOutcome.id)\
        .order_by(LearningOutcome.id, Lesson.order).all()
        
    # العثور على ترتيب الدرس الحالي
    try:
        current_index = next(i for i, l in enumerate(unit_lessons) if l.id == lesson_id)
    except StopIteration:
        return {'accessible': True} # should not happen if logic is correct
        
    # إذا كان الدرس الأول، فهو متاح دائماً
    if current_index == 0:
        return {'accessible': True}
        
    # التحقق من الدرس السابق
    previous_lesson = unit_lessons[current_index - 1]
    
    # هل اكتمل الدرس السابق؟
    progress = LessonProgress.query.filter_by(
        student_id=session['student_id'],
        lesson_id=previous_lesson.id
    ).first()
    
    if not progress or not progress.completed:
        # التحقق مما إذا كان هناك اختبار للدرس السابق ويجب اجتيازه
        # حالياً نتحقق فقط من الإكمال (completed)
        return {
            'accessible': False, 
            'message': f'عذراً، يجب إكمال الدرس السابق "{previous_lesson.title}" أولاً',
            'redirect_to': previous_lesson.id
        }
        
    # التحقق من اجتياز اختبار الدرس السابق (إذا وجد)
    prev_questions = Question.query.filter_by(lesson_id=previous_lesson.id).count()
    if prev_questions > 0:
        if not progress.quiz_completed or (progress.quiz_score / prev_questions * 100 < 50):
             return {
                'accessible': False, 
                'message': f'عذراً، يجب اجتياز اختبار الدرس السابق "{previous_lesson.title}" أولاً',
                'redirect_to': previous_lesson.id
            }
            
    return {'accessible': True}

@app.route('/experiment/<int:experiment_id>')
def experiment_detail(experiment_id):
    """تفاصيل التجربة"""
    experiment = Experiment.query.get_or_404(experiment_id)
    return render_template('experiment.html', experiment=experiment)

@app.route('/quiz/<int:lesson_id>', methods=['GET', 'POST'])
def quiz(lesson_id):
    """اختبار الدرس"""
    if 'student_id' not in session:
        return redirect(url_for('login'))

    lesson = Lesson.query.get_or_404(lesson_id)
    
    # التحقق من الوصول للدرس أولاً
    access_result = check_lesson_access_logic(lesson.id)
    if not access_result['accessible']:
        flash(access_result['message'], 'warning')
        if access_result.get('redirect_to'):
            return redirect(url_for('lesson_detail', lesson_id=access_result['redirect_to']))
        return redirect(url_for('unit_details', unit_id=lesson.unit_id))
        
    questions = Question.query.filter_by(lesson_id=lesson_id).all()
    
    if request.method == 'POST':
        score = 0
        total = len(questions)
        results = []
        
        for question in questions:
            user_answer = request.form.get(f'question_{question.id}')
            is_correct = user_answer == question.correct_answer
            if is_correct:
                score += 1
            results.append({
                'question': question.question_text,
                'user_answer': user_answer,
                'correct_answer': question.correct_answer,
                'is_correct': is_correct
            })
        
        # حفظ النتيجة
        student_id = session['student_id']
        progress = LessonProgress.query.filter_by(
            student_id=student_id,
            lesson_id=lesson_id
        ).first()
        
        if not progress:
            progress = LessonProgress(
                student_id=student_id,
                lesson_id=lesson_id,
                quiz_completed=True,
                quiz_score=score
            )
            db.session.add(progress)
        else:
            progress.quiz_completed = True
            progress.quiz_score = score
        
        db.session.commit()
        
        percentage = (score / total * 100) if total > 0 else 0
        
        # تحديد الدرس التالي
        next_lesson = None
        if percentage >= 50: # النجاح من 50%
            unit_lessons = Lesson.query.filter_by(unit_id=lesson.unit_id)\
                .join(LearningOutcome, Lesson.learning_outcome_id == LearningOutcome.id)\
                .order_by(LearningOutcome.id, Lesson.order).all()
            
            try:
                current_index = next(i for i, l in enumerate(unit_lessons) if l.id == lesson_id)
                if current_index + 1 < len(unit_lessons):
                    next_lesson = unit_lessons[current_index + 1]
            except StopIteration:
                pass
        
        return render_template('quiz_result.html', 
                              score=score, 
                              total=total, 
                              percentage=percentage,
                              results=results,
                              lesson=lesson,
                              next_lesson=next_lesson)
    
    return render_template('quiz.html', lesson=lesson, questions=questions)

@app.route('/students', methods=['GET', 'POST'])
def students():
    """إدارة الطلاب"""
    if request.method == 'POST':
        name = request.form.get('name')
        student_id = request.form.get('student_id')
        phone = request.form.get('phone')
        
        new_student = Student(name=name, student_id=student_id, phone=phone)
        db.session.add(new_student)
        db.session.commit()
        flash('تم إضافة الطالب بنجاح', 'success')
    
    students_list = Student.query.all()
    return render_template('students.html', students=students_list)

@app.route('/evaluate/<int:student_id>/<int:outcome_id>', methods=['GET', 'POST'])
def evaluate_student(student_id, outcome_id):
    """تقييم الطالب"""
    student = Student.query.get_or_404(student_id)
    outcome = LearningOutcome.query.get_or_404(outcome_id)
    criteria = EvaluationCriterion.query.filter_by(learning_outcome_id=outcome_id).all()
    
    if request.method == 'POST':
        evaluator_name = request.form.get('evaluator_name')
        
        for criterion in criteria:
            score = request.form.get(f'score_{criterion.id}')
            notes = request.form.get(f'notes_{criterion.id}')
            
            evaluation = Evaluation(
                student_id=student_id,
                learning_outcome_id=outcome_id,
                criterion_id=criterion.id,
                score=float(score) if score else 0,
                evaluator_name=evaluator_name,
                notes=notes
            )
            db.session.add(evaluation)
        
        db.session.commit()
        flash('تم حفظ التقييم بنجاح', 'success')
        return redirect(url_for('students'))
    
    return render_template('evaluate.html', student=student, outcome=outcome, criteria=criteria)

@app.route('/student_progress/<int:student_id>')
def student_progress(student_id):
    """تقدم الطالب"""
    student = Student.query.get_or_404(student_id)
    evaluations = Evaluation.query.filter_by(student_id=student_id).all()
    
    outcomes = LearningOutcome.query.all()
    progress = {}
    
    for outcome in outcomes:
        outcome_evals = [e for e in evaluations if e.learning_outcome_id == outcome.id]
        if outcome_evals:
            total_score = sum([e.score for e in outcome_evals])
            max_score = sum([EvaluationCriterion.query.get(e.criterion_id).max_score for e in outcome_evals])
            progress[outcome.id] = {
                'title': outcome.title,
                'score': total_score,
                'max_score': max_score,
                'percentage': (total_score / max_score * 100) if max_score > 0 else 0
            }
    
    return render_template('student_progress.html', student=student, progress=progress, outcomes=outcomes)

@app.route('/gallery')
def gallery():
    """معرض الصور"""
    experiments = Experiment.query.all()
    return render_template('gallery.html', experiments=experiments)

@app.route('/resources')
def resources():
    """الموارد التعليمية"""
    return render_template('resources.html')

@app.route('/diagrams')
def diagrams():
    """مخططات أنظمة الطاقة الشمسية"""
    return render_template('diagrams.html')

@app.route('/interactive_lab')
def interactive_lab():
    """المختبر التفاعلي"""
    return render_template('interactive_lab.html')

# ==================== لوحة تحكم الطالب ====================

@app.route('/student_dashboard')
def student_dashboard():
    """لوحة تحكم الطالب - عرض الوحدات"""
    if 'student_id' not in session:
        flash('يرجى تسجيل الدخول أولاً', 'warning')
        return redirect(url_for('login'))
    
    student = Student.query.get(session['student_id'])
    
    if not student:
        session.clear()
        flash('حساب الطالب غير موجود، يرجى تسجيل الدخول مجدداً', 'danger')
        return redirect(url_for('login'))
    
    # التأكد من تحديد الفصل الدراسي (افتراضياً الصف الثالث الفصل الثاني)
    if not student.semester_id:
        grade = Grade.query.filter_by(grade_number=3).first()
        if grade:
            sem = Semester.query.filter_by(grade_id=grade.id, semester_number=2).first()
            if sem:
                student.semester_id = sem.id
                student.grade_id = grade.id
                db.session.commit()
    
    units = []
    if student.semester_id:
        units = Unit.query.filter_by(semester_id=student.semester_id, is_active=True).order_by(Unit.order).all()
    
    return render_template('student_dashboard.html', student=student, units=units)

@app.route('/unit_details/<int:unit_id>')
def unit_details(unit_id):
    """عرض تفاصيل الوحدة - المخرجات والدروس"""
    if 'student_id' not in session:
        flash('يرجى تسجيل الدخول أولاً', 'warning')
        return redirect(url_for('login'))
        
    student = Student.query.get(session['student_id'])
    unit = Unit.query.get_or_404(unit_id)
    
    # جلب الدروس في هذه الوحدة
    lessons = Lesson.query.filter_by(unit_id=unit.id).order_by(Lesson.order).all()
    
    # جلب المخرجات المرتبطة بهذه الدروس
    outcome_ids = set(l.learning_outcome_id for l in lessons if l.learning_outcome_id)
    outcomes = LearningOutcome.query.filter(LearningOutcome.id.in_(outcome_ids)).all()
    
    # حساب تقدم الطالب وإمكانية الوصول
    lesson_progress = {}
    
    # ترتيب الدروس بنفس المنطق المستخدم في check_lesson_access_logic
    ordered_lessons = Lesson.query.filter_by(unit_id=unit.id)\
        .join(LearningOutcome, Lesson.learning_outcome_id == LearningOutcome.id)\
        .order_by(LearningOutcome.id, Lesson.order).all()
        
    previous_completed = True # الدرس الأول متاح دائماً
    
    for lesson in ordered_lessons:
        progress = LessonProgress.query.filter_by(
            student_id=student.id, 
            lesson_id=lesson.id
        ).first()
        
        is_completed = progress.completed if progress else False
        quiz_completed = progress.quiz_completed if progress else False
        quiz_score = progress.quiz_score if progress else None
        
        # التحقق من وجود أسئلة للدرس
        has_questions = Question.query.filter_by(lesson_id=lesson.id).count() > 0
        quiz_passed = (not has_questions) or (quiz_completed and (quiz_score / Question.query.filter_by(lesson_id=lesson.id).count() * 100 >= 50))
        
        # الدرس متاح إذا كان السابق مكتملاً (واجتاز الاختبار إذا وجد)
        accessible = previous_completed
        
        lesson_progress[lesson.id] = {
            'completed': is_completed,
            'quiz_completed': quiz_completed,
            'quiz_score': quiz_score,
            'accessible': accessible,
            'quiz_passed': quiz_passed
        }
        
        # تحديث الحالة للدرس التالي
        # يجب أن يكون الدرس الحالي مكتملاً واجتاز الاختبار لفتح الدرس التالي
        previous_completed = is_completed and quiz_passed
        
    return render_template('unit_details.html', 
                         student=student, 
                         unit=unit, 
                         outcomes=outcomes, 
                         lessons=lessons,
                         lesson_progress=lesson_progress)

# ==================== تتبع تقدم الطالب ====================

@app.route('/complete_lesson/<int:lesson_id>', methods=['POST'])
def complete_lesson(lesson_id):
    """تحديد الدرس كمكتمل"""
    if 'student_id' not in session:
        return {'success': False, 'message': 'يرجى تسجيل الدخول'}, 401
    
    lesson = Lesson.query.get_or_404(lesson_id)
    student_id = session['student_id']
    
    # البحث عن تقدم موجود أو إنشاء جديد
    progress = LessonProgress.query.filter_by(
        student_id=student_id,
        lesson_id=lesson_id
    ).first()
    
    if not progress:
        progress = LessonProgress(
            student_id=student_id,
            lesson_id=lesson_id,
            completed=True,
            completed_at=datetime.utcnow()
        )
        db.session.add(progress)
    else:
        progress.completed = True
        progress.completed_at = datetime.utcnow()
    
    db.session.commit()
    
    return {'success': True, 'message': 'تم تحديد الدرس كمكتمل'}

@app.route('/save_quiz_result/<int:lesson_id>', methods=['POST'])
def save_quiz_result(lesson_id):
    """حفظ نتيجة الاختبار"""
    if 'student_id' not in session:
        return {'success': False, 'message': 'يرجى تسجيل الدخول'}, 401
    
    data = request.get_json()
    score = data.get('score', 0)
    total = data.get('total', 0)
    
    lesson = Lesson.query.get_or_404(lesson_id)
    student_id = session['student_id']
    
    # البحث عن تقدم موجود أو إنشاء جديد
    progress = LessonProgress.query.filter_by(
        student_id=student_id,
        lesson_id=lesson_id
    ).first()
    
    if not progress:
        progress = LessonProgress(
            student_id=student_id,
            lesson_id=lesson_id,
            quiz_completed=True,
            quiz_score=score
        )
        db.session.add(progress)
    else:
        progress.quiz_completed = True
        progress.quiz_score = score
    
    db.session.commit()
    
    return {'success': True, 'message': 'تم حفظ النتيجة'}

@app.route('/check_lesson_access/<int:lesson_id>')
def check_lesson_access(lesson_id):
    """التحقق من إمكانية الوصول للدرس"""
    result = check_lesson_access_logic(lesson_id)
    return result, 200

@app.route('/check_quiz_access/<int:lesson_id>')
def check_quiz_access(lesson_id):
    """التحقق من إمكانية الوصول للاختبار"""
    if 'student_id' not in session:
        return {'accessible': False, 'message': 'يرجى تسجيل الدخول'}, 200
    
    lesson = Lesson.query.get_or_404(lesson_id)
    
    # التحقق من إكمال الدرس أولاً
    progress = LessonProgress.query.filter_by(
        student_id=session['student_id'],
        lesson_id=lesson_id
    ).first()
    
    if not progress or not progress.completed:
        return {
            'accessible': False, 
            'message': 'يرجى قراءة الدرس وإكماله قبل تقديم الاختبار'
        }, 200
    
    return {'accessible': True, 'message': 'مسموح'}, 200

# ==================== تشغيل التطبيق ====================

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        initialize_data()
    app.run(debug=True, host='0.0.0.0', port=5000)

# Vercel deployment hook
if os.environ.get('VERCEL'):
    with app.app_context():
        db.create_all()
        # Check if data needs to be initialized
        # Check if Grades table is empty as a proxy for uninitialized DB
        try:
            if not Grade.query.first():
                initialize_data()
        except:
            # Table might not exist yet if create_all failed or race condition
            pass
