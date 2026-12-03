import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import plotly.graph_objects as go
import plotly.express as px
import os

# === КАСТОМНЫЙ CSS ДИЗАЙН ===
st.set_page_config(page_title="Репетитор.Про", page_icon="🎓", layout="wide")

st.markdown("""
<style>
    .main { background-color: #fafafa; }
    .css-1d391kg { background: linear-gradient(180deg, #6366f1 0%, #8b5cf6 100%); }
    .css-1d391kg .stSidebarContent { color: white; }
    .css-1d391kg h1, .css-1d391kg h2, .css-1d391kg h3 { color: white !important; }
    .css-1d391kg .stButton button { background-color: rgba(255,255,255,0.2); color: white; border: 1px solid rgba(255,255,255,0.3); }
    h1 { color: #1f2937; font-weight: 700; margin-bottom: 1.5rem; }
    h2 { color: #4b5563; font-weight: 600; }
    h3 { color: #6366f1; font-weight: 600; }
    .stButton > button { background-color: #6366f1; color: white; border: none; border-radius: 8px; padding: 0.5rem 1.5rem; font-weight: 500; transition: all 0.2s; }
    .stButton > button:hover { background-color: #4f46e5; transform: translateY(-1px); box-shadow: 0 4px 12px rgba(99, 102, 241, 0.3); }
    .stAlert { border-radius: 8px; border: none; }
    .stSuccess { background-color: #d1fae5; color: #065f46; border-radius: 8px; }
    .stError { background-color: #fee2e2; color: #991b1b; border-radius: 8px; }
    .stWarning { background-color: #fef3c7; color: #92400e; border-radius: 8px; }
    .stInfo { background-color: #e0e7ff; color: #3730a3; border-radius: 8px; }
    .stDataFrame { border-radius: 12px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.05); }
    .stTextInput > div > div > input, .stNumberInput > div > div > input { border-radius: 8px; border: 1px solid #e5e7eb; padding: 0.5rem; }
    .stTextInput > div > div > input:focus, .stNumberInput > div > div > input:focus { border-color: #6366f1; box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1); }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    .stTabs [data-baseweb="tab"] { border-radius: 8px; padding: 10px 20px; background-color: #f3f4f6; color: #4b5563; }
    .stTabs [aria-selected="true"] { background-color: #6366f1; color: white; }
    .metric-card { background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); border-left: 4px solid #6366f1; }
    .dataframe { border-radius: 12px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
    .dataframe th { background-color: #6366f1 !important; color: white !important; font-weight: 600; padding: 12px; text-align: left; }
    .dataframe td { padding: 10px 12px; border-bottom: 1px solid #e5e7eb; }
    .dataframe tr:nth-child(even) { background-color: #f9fafb; }
    .dataframe tr:hover { background-color: #eef2ff; }
</style>
""", unsafe_allow_html=True)

# === БАЗА ДАННЫХ ===
def init_db():
    conn = sqlite3.connect('tutor_data.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT, role TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS students
                 (id INTEGER PRIMARY KEY, name TEXT, subject TEXT, rate REAL, phone TEXT, balance REAL DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS schedule
                 (id INTEGER PRIMARY KEY, student_name TEXT, subject TEXT, lesson_date TEXT, lesson_time TEXT, status TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS materials
                 (id INTEGER PRIMARY KEY, student_name TEXT, title TEXT, description TEXT, file_name TEXT, upload_date TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS reports
                 (id INTEGER PRIMARY KEY, student_name TEXT, lesson_date TEXT, topics_covered TEXT, progress_notes TEXT, homework TEXT, created_at TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS payments
                 (id INTEGER PRIMARY KEY, student_name TEXT, amount REAL, payment_date TEXT, type TEXT)''')
    try:
        c.execute("INSERT INTO users (username, password, role) VALUES ('admin', '123', 'manager')")
    except:
        pass
    conn.commit()
    conn.close()

init_db()

if not os.path.exists('materials'):
    os.makedirs('materials')

def format_date(date_str):
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d')
        return dt.strftime('%d.%m.%Y'), dt.strftime('%A')
    except:
        return date_str, ''

def format_money(amount):
    return f"{int(amount):,} ₽".replace(",", " ")

DAYS_RU = {
    'Monday': 'Понедельник', 'Tuesday': 'Вторник', 'Wednesday': 'Среда',
    'Thursday': 'Четверг', 'Friday': 'Пятница', 'Saturday': 'Суббота', 'Sunday': 'Воскресенье'
}
DAYS_SHORT = {0: 'Пн', 1: 'Вт', 2: 'Ср', 3: 'Чт', 4: 'Пт', 5: 'Сб', 6: 'Вс'}

# === СОСТОЯНИЕ ВХОДА И СЕССИИ ===
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'editing_student' not in st.session_state:
    st.session_state.editing_student = None
if 'deleting_student' not in st.session_state:
    st.session_state.deleting_student = None

# === СТРАНИЦА ВХОДА ===
if not st.session_state.logged_in:
    st.markdown("""
    <div style="text-align: center; padding: 3rem 0;">
        <h1 style="font-size: 3rem; margin-bottom: 0.5rem;">🎓 Репетитор.Про</h1>
        <p style="color: #6b7280; font-size: 1.2rem;">Система управления для частных преподавателей</p>
    </div>
    """, unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["🔑 Вход", "📝 Регистрация"])
    
    with tab1:
        st.markdown("### Войдите в свой аккаунт")
        u = st.text_input("Логин", placeholder="Введите логин")
        p = st.text_input("Пароль", type="password", placeholder="Введите пароль")
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("Войти →", use_container_width=True):
                conn = sqlite3.connect('tutor_data.db')
                c = conn.cursor()
                c.execute("SELECT * FROM users WHERE username=? AND password=?", (u, p))
                user = c.fetchone()
                conn.close()
                if user:
                    st.session_state.logged_in = True
                    st.session_state.username = user[1]
                    st.session_state.role = user[3]
                    st.rerun()
                else:
                    st.error("❌ Неверный логин или пароль")
        st.markdown("---")
        st.info("💡 **Тестовый доступ:** логин `admin`, пароль `123`")
        
    with tab2:
        st.markdown("### Создайте новый аккаунт")
        nu = st.text_input("Придумайте логин")
        np_ = st.text_input("Придумайте пароль", type="password")
        nr = st.selectbox("Выберите роль", ["Руководитель (Владелец)", "Преподаватель"])
        if st.button("Зарегистрироваться", use_container_width=True):
            conn = sqlite3.connect('tutor_data.db')
            c = conn.cursor()
            try:
                c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", (nu, np_, nr))
                conn.commit()
                st.success("✅ Аккаунт создан! Теперь войдите.")
            except:
                st.error("❌ Такой логин уже занят")
            finally:
                conn.close()

# === ГЛАВНАЯ ПАНЕЛЬ ===
else:
    st.sidebar.markdown(f"""
    <div style="text-align: center; padding: 1rem 0;">
        <div style="font-size: 3rem; margin-bottom: 0.5rem;">🎓</div>
        <h2 style="color: white; margin: 0;">Репетитор.Про</h2>
    </div>
    """, unsafe_allow_html=True)
    st.sidebar.markdown("---")
    st.sidebar.markdown(f"### 👤 {st.session_state.username}")
    st.sidebar.markdown(f"**Роль:** {st.session_state.role}")
    st.sidebar.markdown("---")
    if st.sidebar.button("🚪 Выйти", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); 
                padding: 2rem; border-radius: 16px; margin-bottom: 2rem; color: white;">
        <h1 style="margin: 0; color: white;">Добро пожаловать, {st.session_state.username}! 👋</h1>
        <p style="margin: 0.5rem 0 0 0; opacity: 0.9;">Управляйте учениками, финансами и расписанием в одном месте</p>
    </div>
    """, unsafe_allow_html=True)
    
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["👥 Ученики", "💰 Финансы", "📅 Расписание", "📚 Материалы", "📝 Отчёты", "📊 Дашборд"])
    
    # === ВКЛАДКА 1: УЧЕНИКИ ===
    with tab1:
        st.markdown("### ➕ Добавить нового ученика")
        with st.container():
            st.markdown("""<div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); margin-bottom: 1rem;">""", unsafe_allow_html=True)
            col1, col2 = st.columns(2)
            with col1:
                s_name = st.text_input("Имя ученика", placeholder="Например: Иван Петров", key="add_name")
                s_subj = st.text_input("Предмет", placeholder="Например: Математика", key="add_subj")
            with col2:
                s_rate = st.number_input("Ставка за урок (руб)", min_value=0, value=None, placeholder="Введите сумму", step=100, key="add_rate")
                s_phone = st.text_input("Телефон родителя", placeholder="+7 (900) 000-00-00", key="add_phone")
            if st.button("💾 Сохранить ученика", use_container_width=True, key="btn_add_student"):
                if s_name and s_rate is not None:
                    conn = sqlite3.connect('tutor_data.db')
                    c = conn.cursor()
                    c.execute("INSERT INTO students (name, subject, rate, phone, balance) VALUES (?, ?, ?, ?, 0)", (s_name, s_subj, s_rate, s_phone))
                    conn.commit()
                    conn.close()
                    st.success(f"✅ Ученик **{s_name}** успешно добавлен!")
                    st.rerun()
                else:
                    st.warning("⚠️ Заполните имя ученика и ставку за урок")
            st.markdown("</div>", unsafe_allow_html=True)
        
        st.markdown("### 📋 Мои ученики")
        conn = sqlite3.connect('tutor_data.db')
        df = pd.read_sql_query("SELECT * FROM students", conn)
        conn.close()
        
        if len(df) > 0:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f"""<div class="metric-card"><div style="font-size: 2rem; color: #6366f1;">👥</div><div style="font-size: 1.5rem; font-weight: 700;">{len(df)}</div><div style="color: #6b7280;">Всего учеников</div></div>""", unsafe_allow_html=True)
            with col2:
                st.markdown(f"""<div class="metric-card"><div style="font-size: 2rem; color: #10b981;">💰</div><div style="font-size: 1.5rem; font-weight: 700;">{format_money(df['balance'].sum())}</div><div style="color: #6b7280;">Общий баланс</div></div>""", unsafe_allow_html=True)
            with col3:
                st.markdown(f"""<div class="metric-card"><div style="font-size: 2rem; color: #f59e0b;">📊</div><div style="font-size: 1.5rem; font-weight: 700;">{format_money(df['rate'].mean())}</div><div style="color: #6b7280;">Средняя ставка</div></div>""", unsafe_allow_html=True)
            
            st.markdown("---")
            
            for idx, row in df.iterrows():
                is_editing = (st.session_state.editing_student is not None and st.session_state.editing_student['id'] == row['id'])
                is_deleting = (st.session_state.deleting_student is not None and st.session_state.deleting_student['id'] == row['id'])

                if is_editing:
                    with st.container():
                        st.markdown(f"""<div style="background: #eef2ff; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); margin-bottom: 0.5rem; border-left: 4px solid #6366f1;">""", unsafe_allow_html=True)
                        st.markdown(f"### ✏️ Редактирование: {row['name']}")
                        col1, col2 = st.columns(2)
                        with col1:
                            edit_name = st.text_input("Имя ученика", value=row['name'], key=f"en_{row['id']}")
                            edit_subj = st.text_input("Предмет", value=row['subject'] if row['subject'] else "", key=f"es_{row['id']}")
                        with col2:
                            edit_rate = st.number_input("Ставка за урок (руб)", value=int(row['rate']), step=100, key=f"er_{row['id']}")
                            edit_phone = st.text_input("Телефон родителя", value=row['phone'] if row['phone'] else "", key=f"ep_{row['id']}")
                        col_btn1, col_btn2 = st.columns(2)
                        with col_btn1:
                            if st.button("💾 Сохранить изменения", use_container_width=True, key=f"save_{row['id']}"):
                                if edit_name and edit_rate > 0:
                                    conn = sqlite3.connect('tutor_data.db')
                                    c = conn.cursor()
                                    c.execute("UPDATE students SET name=?, subject=?, rate=?, phone=? WHERE id=?", (edit_name, edit_subj, edit_rate, edit_phone, row['id']))
                                    conn.commit()
                                    conn.close()
                                    st.success(f"✅ Данные ученика **{edit_name}** обновлены!")
                                    st.session_state.editing_student = None
                                    st.rerun()
                                else:
                                    st.warning("⚠️ Заполните имя и ставку")
                        with col_btn2:
                            if st.button("❌ Отмена", use_container_width=True, key=f"cancel_edit_{row['id']}"):
                                st.session_state.editing_student = None
                                st.rerun()
                        st.markdown("</div>", unsafe_allow_html=True)

                elif is_deleting:
                    with st.container():
                        st.markdown(f"""<div style="background: #fee2e2; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); margin-bottom: 0.5rem; border-left: 4px solid #f43f5e;">""", unsafe_allow_html=True)
                        st.warning(f"⚠️ Вы собираетесь удалить ученика **{row['name']}**. Это действие нельзя отменить!")
                        col_btn1, col_btn2 = st.columns(2)
                        with col_btn1:
                            if st.button("✅ Да, удалить", use_container_width=True, key=f"yes_del_{row['id']}"):
                                conn = sqlite3.connect('tutor_data.db')
                                c = conn.cursor()
                                c.execute("DELETE FROM students WHERE id = ?", (row['id'],))
                                conn.commit()
                                conn.close()
                                st.success(f"✅ Ученик **{row['name']}** удален!")
                                st.session_state.deleting_student = None
                                st.rerun()
                        with col_btn2:
                            if st.button("❌ Отмена", use_container_width=True, key=f"no_del_{row['id']}"):
                                st.session_state.deleting_student = None
                                st.rerun()
                        st.markdown("</div>", unsafe_allow_html=True)

                else:
                    with st.container():
                        st.markdown(f"""
                        <div style="background: white; padding: 1rem; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.05); margin-bottom: 0.5rem;">
                            <strong>{row['name']}</strong> — {row['subject']}<br>
                            <small>Ставка: {format_money(row['rate'])} | Баланс: {format_money(row['balance'])} | Тел: {row['phone'] if row['phone'] else 'не указан'}</small>
                        </div>
                        """, unsafe_allow_html=True)
                        col_b1, col_b2 = st.columns(2)
                        with col_b1:
                            if st.button("✏️ Редактировать", key=f"edit_btn_{row['id']}"):
                                st.session_state.editing_student = row.to_dict()
                                st.rerun()
                        with col_b2:
                            if st.button("🗑 Удалить", key=f"del_student_{row['id']}"):
                                st.session_state.deleting_student = row.to_dict()
                                st.rerun()
        else:
            st.info("📝 Список учеников пока пуст.")

    # === ВКЛАДКА 2: ФИНАНСЫ ===
    with tab2:
        st.markdown("### 💰 Управление балансом учеников")
        conn = sqlite3.connect('tutor_data.db')
        df_students = pd.read_sql_query("SELECT id, name, rate, balance FROM students", conn)
        conn.close()
        if len(df_students) > 0:
            selected_student = st.selectbox("Выберите ученика", df_students['name'].tolist())
            current_data = df_students[df_students['name'] == selected_student].iloc[0]
            current_rate = current_data['rate']
            current_balance = current_data['balance']
            balance_color = "#10b981" if current_balance >= current_rate else "#f43f5e"
            st.markdown(f"""<div style="background: white; padding: 2rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); margin-bottom: 2rem; border-left: 4px solid {balance_color};"><div style="display: flex; justify-content: space-between; align-items: center;"><div><div style="color: #6b7280; font-size: 0.9rem;">Текущий баланс</div><div style="font-size: 2.5rem; font-weight: 700; color: {balance_color};">{format_money(current_balance)}</div></div><div style="text-align: right;"><div style="color: #6b7280; font-size: 0.9rem;">Стоимость урока</div><div style="font-size: 1.5rem; font-weight: 600; color: #6366f1;">{format_money(current_rate)}</div></div></div></div>""", unsafe_allow_html=True)
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("""<div style="background: #d1fae5; padding: 1.5rem; border-radius: 12px; margin-bottom: 1rem;"><h3 style="color: #065f46; margin-top: 0;">➕ Внести оплату</h3></div>""", unsafe_allow_html=True)
                pay_amount = st.number_input("Сумма оплаты (руб)", min_value=0, value=None, placeholder="Введите сумму", step=500, key="pay")
                if st.button("Пополнить баланс", use_container_width=True):
                    if pay_amount and pay_amount > 0:
                        new_balance = current_balance + pay_amount
                        conn = sqlite3.connect('tutor_data.db')
                        c = conn.cursor()
                        c.execute("UPDATE students SET balance = ? WHERE name = ?", (new_balance, selected_student))
                        c.execute("INSERT INTO payments (student_name, amount, payment_date, type) VALUES (?, ?, ?, ?)", (selected_student, pay_amount, datetime.now().strftime('%Y-%m-%d'), 'payment'))
                        conn.commit()
                        conn.close()
                        st.success(f"✅ Баланс пополнен! Новый баланс: **{format_money(new_balance)}**")
                        st.rerun()
                    else:
                        st.warning("⚠️ Введите сумму оплаты")
            with col2:
                st.markdown(f"""<div style="background: #fee2e2; padding: 1.5rem; border-radius: 12px; margin-bottom: 1rem;"><h3 style="color: #991b1b; margin-top: 0;">➖ Списать урок</h3></div>""", unsafe_allow_html=True)
                if st.button(f"Провести урок (-{format_money(current_rate)})", use_container_width=True):
                    new_balance = current_balance - current_rate
                    conn = sqlite3.connect('tutor_data.db')
                    c = conn.cursor()
                    c.execute("UPDATE students SET balance = ? WHERE name = ?", (new_balance, selected_student))
                    conn.commit()
                    conn.close()
                    st.success(f"✅ Урок проведен! Остаток: **{format_money(new_balance)}**")
                    st.rerun()
            st.markdown("### 📊 Сводка по всем ученикам")
            conn = sqlite3.connect('tutor_data.db')
            df_all = pd.read_sql_query("SELECT name, subject, rate, balance FROM students", conn)
            conn.close()
            df_all['Статус оплаты'] = df_all.apply(lambda x: '✅ Оплачено' if x['balance'] >= x['rate'] else '⚠️ Требуется оплата', axis=1)
            df_all.columns = ['Имя ученика', 'Предмет', 'Ставка (руб)', 'Баланс (руб)', 'Статус оплаты']
            st.dataframe(df_all, use_container_width=True)
        else:
            st.info("📝 Сначала добавьте учеников.")

    # === ВКЛАДКА 3: РАСПИСАНИЕ ===
    with tab3:
        st.markdown("### 📅 Планирование уроков")
        conn = sqlite3.connect('tutor_data.db')
        df_students = pd.read_sql_query("SELECT name, rate, subject FROM students", conn)
        conn.close()
        if len(df_students) > 0:
            st.markdown("#### ➕ Запланировать новый урок")
            with st.container():
                st.markdown("""<div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); margin-bottom: 1rem;">""", unsafe_allow_html=True)
                col1, col2, col3 = st.columns(3)
                with col1: sched_student = st.selectbox("Ученик", df_students['name'].tolist(), key="sched_stud")
                with col2: sched_date = st.date_input("Дата урока", key="sched_date", format="DD.MM.YYYY")
                with col3: sched_time = st.time_input("Время урока", key="sched_time")
                if st.button("📌 Запланировать урок", use_container_width=True):
                    student_subject = df_students[df_students['name'] == sched_student]['subject'].values[0]
                    conn = sqlite3.connect('tutor_data.db')
                    c = conn.cursor()
                    c.execute("INSERT INTO schedule (student_name, subject, lesson_date, lesson_time, status) VALUES (?, ?, ?, ?, 'planned')", (sched_student, student_subject, str(sched_date), str(sched_time)))
                    conn.commit()
                    conn.close()
                    st.success("✅ Урок добавлен в расписание!")
                    st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)

            st.markdown("---")
            st.markdown("### 📋 Предстоящие уроки")
            conn = sqlite3.connect('tutor_data.db')
            df_schedule = pd.read_sql_query("SELECT * FROM schedule WHERE status = 'planned' ORDER BY lesson_date, lesson_time", conn)
            conn.close()
            if len(df_schedule) > 0:
                rows_data = []
                for index, row in df_schedule.iterrows():
                    formatted_date, day_en = format_date(row['lesson_date'])
                    day_ru = DAYS_RU.get(day_en, day_en)
                    rows_data.append({'Ученик': row['student_name'], 'Предмет': row['subject'], 'Дата': formatted_date, 'День': day_ru, 'Время': row['lesson_time'][:5]})
                st.dataframe(pd.DataFrame(rows_data), use_container_width=True)
                st.markdown("### ⚙️ Управление уроками")
                for index, row in df_schedule.iterrows():
                    formatted_date, day_en = format_date(row['lesson_date'])
                    day_ru = DAYS_RU.get(day_en, day_en)
                    with st.container():
                        st.markdown(f"""<div style="background: white; padding: 1rem; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.05); margin-bottom: 0.5rem;"><strong>{row['student_name']}</strong> ({row['subject']}) — {formatted_date}, {day_ru}, {row['lesson_time'][:5]}</div>""", unsafe_allow_html=True)
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            if st.button("✅ Проведен", key=f"done_{row['id']}"):
                                conn = sqlite3.connect('tutor_data.db')
                                c = conn.cursor()
                                c.execute("UPDATE schedule SET status = 'done' WHERE id = ?", (row['id'],))
                                c.execute("SELECT rate FROM students WHERE name = ?", (row['student_name'],))
                                rate = c.fetchone()[0]
                                c.execute("SELECT balance FROM students WHERE name = ?", (row['student_name'],))
                                balance = c.fetchone()[0]
                                c.execute("UPDATE students SET balance = ? WHERE name = ?", (balance - rate, row['student_name']))
                                conn.commit()
                                conn.close()
                                st.rerun()
                        with col2:
                            if st.button("❌ Отменен", key=f"cancel_lesson_{row['id']}"):
                                conn = sqlite3.connect('tutor_data.db')
                                c = conn.cursor()
                                c.execute("UPDATE schedule SET status = 'cancelled' WHERE id = ?", (row['id'],))
                                conn.commit()
                                conn.close()
                                st.rerun()
                        with col3:
                            if st.button("🗑 Удалить", key=f"del_lesson_{row['id']}"):
                                conn = sqlite3.connect('tutor_data.db')
                                c = conn.cursor()
                                c.execute("DELETE FROM schedule WHERE id = ?", (row['id'],))
                                conn.commit()
                                conn.close()
                                st.rerun()
            else:
                st.info("📝 Нет запланированных уроков.")

            st.markdown("---")
            st.markdown("### 📊 Недельное расписание")
            def go_previous_week(): st.session_state.view_monday = st.session_state.view_monday - timedelta(weeks=1)
            def go_current_week(): st.session_state.view_monday = datetime.now().date() - timedelta(days=datetime.now().date().weekday())
            def go_next_week(): st.session_state.view_monday = st.session_state.view_monday + timedelta(weeks=1)
            if 'view_monday' not in st.session_state: st.session_state.view_monday = datetime.now().date() - timedelta(days=datetime.now().date().weekday())
            st.markdown("#### 🗓️ Навигация по неделям")
            col1, col2, col3 = st.columns(3)
            with col1: st.button("⏮️ Предыдущая неделя", on_click=go_previous_week, key="btn_prev")
            with col2: st.button("📅 Текущая неделя", on_click=go_current_week, key="btn_current")
            with col3: st.button("Следующая неделя ⏭️", on_click=go_next_week, key="btn_next")
            view_monday = st.session_state.view_monday
            view_sunday = view_monday + timedelta(days=6)
            st.markdown(f"**Текущий просмотр: {view_monday.strftime('%d.%m.%Y')} — {view_sunday.strftime('%d.%m.%Y')}**")
            today = datetime.now().date()
            week_picker = st.date_input("📅 Перейти к конкретной дате:", value=view_monday, min_value=today - timedelta(days=365), max_value=today + timedelta(days=365), format="DD.MM.YYYY", key="week_picker")
            if week_picker != view_monday: st.session_state.view_monday = week_picker - timedelta(days=week_picker.weekday())
            st.markdown("---")
            conn = sqlite3.connect('tutor_data.db')
            df_all_schedule = pd.read_sql_query("SELECT * FROM schedule WHERE status = 'planned'", conn)
            conn.close()
            week_dates = [(view_monday + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(7)]
            week_days_ru = [DAYS_SHORT[i] for i in range(7)]
            week_dates_formatted = [(view_monday + timedelta(days=i)).strftime('%d.%m') for i in range(7)]
            df_week = df_all_schedule[df_all_schedule['lesson_date'].isin(week_dates)].copy() if len(df_all_schedule) > 0 else pd.DataFrame()
            if len(df_week) > 0: df_week['lesson_time'] = df_week['lesson_time'].apply(lambda x: x[:5])
            fig = go.Figure()
            for gx in [i - 0.5 for i in range(8)]: fig.add_shape(type='line', x0=gx, x1=gx, y0=7.5, y1=22.5, line=dict(color='#e5e7eb', width=1), layer='below')
            for gy in range(8, 23): fig.add_shape(type='line', x0=-0.5, x1=6.5, y0=gy, y1=gy, line=dict(color='#e5e7eb', width=1), layer='below')
            if len(df_week) > 0:
                unique_students = df_week['student_name'].unique()
                colors = ['#6366f1', '#f43f5e', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#14b8a6']
                student_colors = {student: colors[i % len(colors)] for i, student in enumerate(unique_students)}
                for idx, row in df_week.iterrows():
                    dt = datetime.strptime(row['lesson_date'], '%Y-%m-%d')
                    day_index = dt.weekday()
                    start_hour = int(row['lesson_time'].split(':')[0])
                    start_minute = int(row['lesson_time'].split(':')[1])
                    start_pos = start_hour + start_minute / 60
                    short_name = row['student_name'].split()[0]
                    fig.add_trace(go.Scatter(x=[day_index - 0.42, day_index + 0.42, day_index + 0.42, day_index - 0.42, day_index - 0.42], y=[start_pos + 0.02, start_pos + 0.02, start_pos + 0.98, start_pos + 0.98, start_pos + 0.02], fill='toself', fillcolor=student_colors[row['student_name']], line=dict(color='white', width=2), mode='none', hovertext=f"<b>{row['student_name']}</b><br>{row['subject']}<br>{row['lesson_time']}", hoverinfo='text', showlegend=False))
                    fig.add_trace(go.Scatter(x=[day_index], y=[start_pos + 0.5], mode='text', text=[f"{short_name}<br>{row['lesson_time']}"], textfont=dict(size=11, color='white', family='Arial Bold'), hoverinfo='skip', showlegend=False))
            fig.update_layout(title=f"Неделя с {view_monday.strftime('%d.%m.%Y')}", xaxis=dict(tickmode='array', tickvals=list(range(7)), ticktext=[f"<b>{d}</b><br>{dt_}" for d, dt_ in zip(week_days_ru, week_dates_formatted)], range=[-0.5, 6.5], showgrid=False, zeroline=False, side='top'), yaxis=dict(tickmode='array', tickvals=[h + 0.5 for h in range(8, 22)], ticktext=[f"{h:02d}:00" for h in range(8, 22)], range=[22.5, 7.5], showgrid=False, zeroline=False, title="Время"), height=700, template='plotly_white', showlegend=False, margin=dict(l=80, r=20, t=80, b=40), plot_bgcolor='white')
            st.plotly_chart(fig, use_container_width=True)
            if len(df_week) > 0:
                st.markdown("### 🎨 Легенда")
                cols = st.columns(len(unique_students))
                for i, student in enumerate(unique_students):
                    with cols[i]: st.markdown(f"""<div style="background: {student_colors[student]}; padding: 0.5rem; border-radius: 6px; text-align: center; color: white; font-weight: 600;">{student}</div>""", unsafe_allow_html=True)
                st.info("💡 Наведите курсор на урок, чтобы увидеть предмет.")
            else:
                st.info(f"📝 На неделю {view_monday.strftime('%d.%m')} — {view_sunday.strftime('%d.%m.%Y')} нет запланированных уроков.")
        else:
            st.info("📝 Сначала добавьте учеников.")

    # === ВКЛАДКА 4: МАТЕРИАЛЫ ===
    with tab4:
        st.markdown("### 📚 Домашние задания и материалы")
        conn = sqlite3.connect('tutor_data.db')
        df_students = pd.read_sql_query("SELECT name FROM students", conn)
        conn.close()
        if len(df_students) > 0:
            st.markdown("#### ➕ Загрузить материал")
            with st.container():
                st.markdown("""<div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); margin-bottom: 1rem;">""", unsafe_allow_html=True)
                col1, col2 = st.columns(2)
                with col1:
                    mat_student = st.selectbox("Для ученика", df_students['name'].tolist(), key="mat_stud")
                    mat_title = st.text_input("Название материала", placeholder="Например: Дроби - теория")
                with col2:
                    mat_desc = st.text_area("Описание", placeholder="Краткое описание материала")
                    uploaded_file = st.file_uploader("Загрузить файл (PDF, изображение)", type=['pdf', 'png', 'jpg', 'jpeg'])
                if st.button("📤 Загрузить материал", use_container_width=True):
                    if mat_title and uploaded_file:
                        file_path = f"materials/{uploaded_file.name}"
                        with open(file_path, "wb") as f: f.write(uploaded_file.getbuffer())
                        conn = sqlite3.connect('tutor_data.db')
                        c = conn.cursor()
                        c.execute("INSERT INTO materials (student_name, title, description, file_name, upload_date) VALUES (?, ?, ?, ?, ?)", (mat_student, mat_title, mat_desc, uploaded_file.name, datetime.now().strftime('%Y-%m-%d')))
                        conn.commit()
                        conn.close()
                        st.success(f"✅ Материал '{mat_title}' загружен для {mat_student}!")
                        st.rerun()
                    else:
                        st.warning("⚠️ Заполните название и загрузите файл")
                st.markdown("</div>", unsafe_allow_html=True)
            
            st.markdown("### 📋 Загруженные материалы")
            conn = sqlite3.connect('tutor_data.db')
            df_materials = pd.read_sql_query("SELECT * FROM materials ORDER BY upload_date DESC", conn)
            conn.close()
            if len(df_materials) > 0:
                for idx, row in df_materials.iterrows():
                    file_path = f"materials/{row['file_name']}"
                    with st.container():
                        st.markdown(f"""<div style="background: white; padding: 1rem; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.05); margin-bottom: 0.5rem;"><strong>{row['title']}</strong> — {row['student_name']}<br><small>{row['description']} | Загружено: {row['upload_date']}</small></div>""", unsafe_allow_html=True)
                        col1, col2, col3 = st.columns([3, 1, 1])
                        with col1: st.write(f"📄 {row['file_name']}")
                        with col2:
                            if os.path.exists(file_path):
                                with open(file_path, "rb") as f: st.download_button("⬇️ Скачать", f, file_name=row['file_name'], key=f"download_{row['id']}")
                        with col3:
                            if st.button("🗑 Удалить", key=f"del_mat_{row['id']}"):
                                conn = sqlite3.connect('tutor_data.db')
                                c = conn.cursor()
                                c.execute("DELETE FROM materials WHERE id = ?", (row['id'],))
                                if os.path.exists(file_path): os.remove(file_path)
                                conn.commit()
                                conn.close()
                                st.rerun()
            else:
                st.info("📝 Материалы пока не загружены.")
        else:
            st.info("📝 Сначала добавьте учеников.")

    # === ВКЛАДКА 5: ОТЧЁТЫ ===
    with tab5:
        st.markdown("### 📝 Отчёты для родителей")
        conn = sqlite3.connect('tutor_data.db')
        df_students = pd.read_sql_query("SELECT name, subject FROM students", conn)
        conn.close()
        if len(df_students) > 0:
            st.markdown("#### ➕ Создать отчёт после урока")
            with st.container():
                st.markdown("""<div style="background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); margin-bottom: 1rem;">""", unsafe_allow_html=True)
                col1, col2 = st.columns(2)
                with col1:
                    rep_student = st.selectbox("Ученик", df_students['name'].tolist(), key="rep_stud")
                    rep_date = st.date_input("Дата урока", key="rep_date", format="DD.MM.YYYY")
                with col2:
                    rep_topic = st.text_input("Тема урока", placeholder="Например: Дроби")
                    rep_progress = st.selectbox("Прогресс", ["Отлично усвоил", "Хорошо, но нужно повторить", "Были сложности", "Тема не усвоена"], key="rep_progress")
                rep_notes = st.text_area("Комментарий для родителя", placeholder="Что удалось, над чем поработать...", height=100)
                rep_homework = st.text_area("Домашнее задание", placeholder="Что задать на дом...", height=80)
                if st.button("📝 Создать отчёт", use_container_width=True):
                    if rep_topic:
                        conn = sqlite3.connect('tutor_data.db')
                        c = conn.cursor()
                        c.execute("INSERT INTO reports (student_name, lesson_date, topics_covered, progress_notes, homework, created_at) VALUES (?, ?, ?, ?, ?, ?)", (rep_student, str(rep_date), rep_topic, rep_notes, rep_homework, datetime.now().strftime('%Y-%m-%d %H:%M')))
                        conn.commit()
                        conn.close()
                        subject = df_students[df_students['name'] == rep_student]['subject'].values[0]
                        report_text = f"""Здравствуйте! 

Сегодня ({rep_date.strftime('%d.%m.%Y')}) у {rep_student} был урок по предмету {subject}.

📚 Тема: {rep_topic}
📊 Прогресс: {rep_progress}

{rep_notes}

📝 Домашнее задание:
{rep_homework}

С уважением, ваш репетитор."""
                        st.success("✅ Отчёт создан!")
                        st.markdown("### 📋 Текст для отправки родителю:")
                        st.text_area("Скопируйте текст ниже:", value=report_text, height=200, key="report_text")
                        st.info("💡 Скопируйте текст и отправьте родителю в WhatsApp или Telegram")
                    else:
                        st.warning("⚠️ Укажите тему урока")
                st.markdown("</div>", unsafe_allow_html=True)
            
            st.markdown("### 📋 История отчётов")
            conn = sqlite3.connect('tutor_data.db')
            df_reports = pd.read_sql_query("SELECT * FROM reports ORDER BY created_at DESC", conn)
            conn.close()
            if len(df_reports) > 0:
                df_reports.columns = ['ID', 'Ученик', 'Дата урока', 'Тема', 'Прогресс', 'Домашнее задание', 'Создан']
                st.dataframe(df_reports[['Ученик', 'Дата урока', 'Тема', 'Прогресс', 'Создан']], use_container_width=True)
            else:
                st.info("📝 Отчёты пока не созданы.")
        else:
            st.info("📝 Сначала добавьте учеников.")

    # === НАПОМИНАНИЯ ===
    with st.expander("🔔 Умные напоминания"):
        st.markdown("### 🔔 Автоматические напоминания")
        conn = sqlite3.connect('tutor_data.db')
        df_students = pd.read_sql_query("SELECT name, phone, balance, rate FROM students", conn)
        df_schedule = pd.read_sql_query("SELECT * FROM schedule WHERE status = 'planned'", conn)
        conn.close()
        if len(df_students) > 0:
            st.markdown("#### 📅 Напоминания об уроках")
            today = datetime.now().date()
            upcoming_lessons = df_schedule[df_schedule['lesson_date'] >= str(today)].sort_values('lesson_date').head(10)
            if len(upcoming_lessons) > 0:
                for idx, row in upcoming_lessons.iterrows():
                    formatted_date, day_ru = format_date(row['lesson_date'])
                    day_name = DAYS_RU.get(day_ru, day_ru)
                    st.markdown(f"""<div style="background: white; padding: 1rem; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.05); margin-bottom: 0.5rem;"><strong>{row['student_name']}</strong> — {formatted_date} ({day_name}), {row['lesson_time'][:5]}</div>""", unsafe_allow_html=True)
                    reminder_text = f"Здравствуйте! Напоминаю, что {formatted_date} в {row['lesson_time'][:5]} у нас запланирован урок. Жду вас!"
                    col1, col2 = st.columns([3, 1])
                    with col1: st.text_area("Текст напоминания:", value=reminder_text, height=80, key=f"reminder_{row['id']}")
                    with col2: st.button("📋 Копировать", key=f"copy_{row['id']}")
            else:
                st.info("📝 Нет предстоящих уроков")
            st.markdown("---")
            st.markdown("#### 💰 Напоминания об оплате")
            low_balance = df_students[df_students['balance'] < df_students['rate']]
            if len(low_balance) > 0:
                for idx, row in low_balance.iterrows():
                    st.markdown(f"""<div style="background: #fee2e2; padding: 1rem; border-radius: 8px; border-left: 4px solid #f43f5e; margin-bottom: 0.5rem;"><strong>{row['name']}</strong> — Баланс: {format_money(row['balance'])} (нужно: {format_money(row['rate'])})</div>""", unsafe_allow_html=True)
                    payment_text = f"Здравствуйте! Напоминаю, что баланс {row['name']} составляет {format_money(row['balance'])}. Для продолжения занятий необходимо пополнить баланс. Стоимость урока: {format_money(row['rate'])}. Спасибо!"
                    col1, col2 = st.columns([3, 1])
                    with col1: st.text_area("Текст напоминания об оплате:", value=payment_text, height=100, key=f"payment_{row['name']}")
                    with col2: st.button("📋 Копировать", key=f"copy_payment_{row['name']}")
            else:
                st.success("✅ У всех учеников баланс в норме!")
        else:
            st.info("📝 Сначала добавьте учеников.")

    # === ВКЛАДКА 6: ДАШБОРД ===
    with tab6:
        st.markdown("### 📊 Дашборд аналитики")
        conn = sqlite3.connect('tutor_data.db')
        df_students = pd.read_sql_query("SELECT * FROM students", conn)
        df_schedule = pd.read_sql_query("SELECT * FROM schedule", conn)
        df_payments = pd.read_sql_query("SELECT * FROM payments", conn)
        conn.close()
        
        total_students = len(df_students)
        total_balance = df_students['balance'].sum() if len(df_students) > 0 else 0
        total_revenue = df_payments['amount'].sum() if len(df_payments) > 0 else 0
        avg_rate = df_students['rate'].mean() if len(df_students) > 0 else 0
        completed_lessons = len(df_schedule[df_schedule['status'] == 'done']) if len(df_schedule) > 0 else 0
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size: 2rem; color: #6366f1;">👥</div>
                <div style="font-size: 1.5rem; font-weight: 700;">{total_students}</div>
                <div style="color: #6b7280;">Всего учеников</div>
            </div>
            """, unsafe_allow_html=True)
        with col2:
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size: 2rem; color: #10b981;">💰</div>
                <div style="font-size: 1.5rem; font-weight: 700;">{format_money(total_revenue)}</div>
                <div style="color: #6b7280;">Общая выручка</div>
            </div>
            """, unsafe_allow_html=True)
        with col3:
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size: 2rem; color: #f59e0b;">📚</div>
                <div style="font-size: 1.5rem; font-weight: 700;">{completed_lessons}</div>
                <div style="color: #6b7280;">Проведено уроков</div>
            </div>
            """, unsafe_allow_html=True)
        with col4:
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size: 2rem; color: #ec4899;">📊</div>
                <div style="font-size: 1.5rem; font-weight: 700;">{format_money(avg_rate)}</div>
                <div style="color: #6b7280;">Средняя ставка</div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        st.markdown("### 💰 Динамика доходов")
        if len(df_payments) > 0:
            df_payments['payment_date'] = pd.to_datetime(df_payments['payment_date'])
            monthly_revenue = df_payments.groupby(df_payments['payment_date'].dt.to_period('M'))['amount'].sum()
            fig_revenue = go.Figure()
            fig_revenue.add_trace(go.Bar(x=[str(period) for period in monthly_revenue.index], y=monthly_revenue.values, marker_color='#6366f1'))
            fig_revenue.update_layout(title="Выручка по месяцам", xaxis_title="Месяц", yaxis_title="Сумма (руб)", height=400)
            st.plotly_chart(fig_revenue, use_container_width=True)
        else:
            st.info("📝 Нет данных об оплатах. Пополните баланс ученика во вкладке «Финансы».")
        
        st.markdown("---")
        st.markdown("### 🏆 Топ учеников по оплате")
        if len(df_payments) > 0:
            top_students = df_payments.groupby('student_name')['amount'].sum().sort_values(ascending=False).head(5)
            fig_top = go.Figure()
            fig_top.add_trace(go.Bar(x=top_students.values, y=top_students.index, orientation='h', marker_color='#10b981'))
            fig_top.update_layout(title="Топ-5 учеников по сумме оплат", xaxis_title="Сумма (руб)", yaxis_title="Ученик", height=300)
            st.plotly_chart(fig_top, use_container_width=True)
        else:
            st.info("📝 Нет данных об оплатах.")
        
        st.markdown("---")
        st.markdown("### 📅 Загрузка по дням недели")
        if len(df_schedule) > 0:
            df_schedule['lesson_date'] = pd.to_datetime(df_schedule['lesson_date'])
            df_schedule['day_of_week'] = df_schedule['lesson_date'].dt.dayofweek
            day_load = df_schedule.groupby('day_of_week').size()
            day_names = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
            fig_load = go.Figure()
            fig_load.add_trace(go.Bar(x=[day_names[i] for i in range(7)], y=[day_load.get(i, 0) for i in range(7)], marker_color='#f59e0b'))
            fig_load.update_layout(title="Количество уроков по дням недели", xaxis_title="День недели", yaxis_title="Количество уроков", height=400)
            st.plotly_chart(fig_load, use_container_width=True)
        else:
            st.info("📝 Нет данных о расписании. Запланируйте урок во вкладке «Расписание».")
        
        st.markdown("---")
        st.markdown("### 📋 База учеников (для выгрузки)")
        if len(df_students) > 0:
            df_students_display = df_students[['name', 'subject', 'rate', 'phone', 'balance']].copy()
            df_students_display.columns = ['Имя ученика', 'Предмет', 'Ставка (руб)', 'Телефон', 'Баланс (руб)']
            st.dataframe(df_students_display, use_container_width=True)
            csv = df_students.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(label="⬇️ Скачать CSV", data=csv, file_name="students.csv", mime="text/csv", key='download-csv')
        else:
            st.info("📝 База учеников пуста. Добавьте первого ученика во вкладке «Ученики».")