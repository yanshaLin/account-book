import pandas as pd
import streamlit as st
from datetime import datetime
import os

# ==================== 页面配置 ====================
st.set_page_config(
    page_title="💰 个人记账本", 
    page_icon="💰", 
    layout="wide"
)

# ==================== 标题 ====================
st.title("💰 我的记账本")
st.caption("📅 记录每一笔收支，做金钱的小管家")

# ==================== 初始化数据文件 ====================
DATA_FILE = "transactions.csv"

def load_data():
    """加载数据"""
    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
        # 确保日期格式正确
        df["日期"] = pd.to_datetime(df["日期"])
        return df
    else:
        # 创建空数据框
        return pd.DataFrame(columns=["日期", "类型", "分类", "金额", "备注"])

def save_data(df):
    """保存数据"""
    df.to_csv(DATA_FILE, index=False)

# ==================== 初始化 session_state ====================
if "df" not in st.session_state:
    st.session_state.df = load_data()

# ==================== 侧边栏：添加收支 ====================
with st.sidebar:
    st.header("➕ 记一笔")
    
    with st.form("add_transaction", clear_on_submit=True):
        # 表单字段
        date = st.date_input("📅 日期", value=datetime.now())
        
        col1, col2 = st.columns(2)
        with col1:
            trans_type = st.selectbox("💰 类型", ["支出", "收入"])
        with col2:
            if trans_type == "支出":
                categories = ["餐饮", "购物", "交通", "娱乐", "医疗", "房租", "其他"]
            else:
                categories = ["工资", "奖金", "理财", "红包", "其他"]
            category = st.selectbox("📁 分类", categories)
        
        amount = st.number_input("💵 金额", min_value=0.01, step=10.0, format="%.2f")
        note = st.text_input("📝 备注", placeholder="可选，如：午餐、买书...")
        
        submitted = st.form_submit_button("💾 保存", use_container_width=True)
        
        if submitted:
            # 添加新记录
            new_row = pd.DataFrame([{
                "日期": date,
                "类型": trans_type,
                "分类": category,
                "金额": amount if trans_type == "收入" else -amount,
                "备注": note
            }])
            st.session_state.df = pd.concat([st.session_state.df, new_row], ignore_index=True)
            save_data(st.session_state.df)
            st.success("✅ 保存成功！")
            st.rerun()
    
    st.markdown("---")
    
    # 删除所有数据按钮
    if st.button("🗑️ 删除所有数据", use_container_width=True):
        st.session_state.df = pd.DataFrame(columns=["日期", "类型", "分类", "金额", "备注"])
        save_data(st.session_state.df)
        st.success("✅ 已清空所有数据")
        st.rerun()

# ==================== 主区域 ====================
# 统计卡片
st.header("📊 本月统计")

# 获取当前月份的数据
today = datetime.now()
current_year = today.year
current_month = today.month

# 筛选本月数据
df_current = st.session_state.df[
    (pd.to_datetime(st.session_state.df["日期"]).dt.year == current_year) &
    (pd.to_datetime(st.session_state.df["日期"]).dt.month == current_month)
]

# 计算统计值
total_income = df_current[df_current["金额"] > 0]["金额"].sum()
total_expense = abs(df_current[df_current["金额"] < 0]["金额"].sum())
balance = total_income - total_expense

# 显示统计卡片
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("📅 当前月份", f"{current_year}年{current_month}月")
with col2:
    st.metric("💰 总收入", f"¥{total_income:,.2f}", delta="收入")
with col3:
    st.metric("💸 总支出", f"¥{total_expense:,.2f}", delta="支出", delta_color="inverse")
with col4:
    st.metric("⚖️ 本月结余", f"¥{balance:,.2f}", 
              delta=f"{balance/total_income*100:.0f}%" if total_income > 0 else None)

# ==================== 可视化图表 ====================
st.header("📈 数据图表")

if not st.session_state.df.empty:
    col_chart1, col_chart2 = st.columns(2)
    
    # 支出分类饼图
    with col_chart1:
        st.subheader("🥧 支出分类占比")
        expense_df = st.session_state.df[st.session_state.df["金额"] < 0].copy()
        if not expense_df.empty:
            expense_df["金额"] = abs(expense_df["金额"])
            category_sum = expense_df.groupby("分类")["金额"].sum()
            st.bar_chart(category_sum)
        else:
            st.info("暂无支出数据")
    
    # 月度收支趋势
    with col_chart2:
        st.subheader("📊 月度收支趋势")
        # 按月份分组统计
        st.session_state.df["月份"] = pd.to_datetime(st.session_state.df["日期"]).dt.strftime("%Y-%m")
        monthly_income = st.session_state.df[st.session_state.df["金额"] > 0].groupby("月份")["金额"].sum()
        monthly_expense = abs(st.session_state.df[st.session_state.df["金额"] < 0].groupby("月份")["金额"].sum())
        
        if not monthly_income.empty or not monthly_expense.empty:
            trend_df = pd.DataFrame({
                "收入": monthly_income,
                "支出": monthly_expense
            }).fillna(0)
            st.line_chart(trend_df)
        else:
            st.info("暂无月度数据")
else:
    st.info("📝 暂无数据，请在左侧添加第一笔记录")

# ==================== 交易记录表格 ====================
st.header("📋 交易记录")

if not st.session_state.df.empty:
    # 筛选器
    col_filter1, col_filter2, col_filter3 = st.columns(3)
    with col_filter1:
        filter_type = st.selectbox("筛选类型", ["全部", "收入", "支出"])
    with col_filter2:
        # 获取所有分类
        all_categories = ["全部"] + list(st.session_state.df["分类"].unique())
        filter_category = st.selectbox("筛选分类", all_categories)
    with col_filter3:
        sort_by = st.selectbox("排序方式", ["日期从新到旧", "日期从旧到新", "金额从高到低"])
    
    # 应用筛选
    df_display = st.session_state.df.copy()
    
    if filter_type == "收入":
        df_display = df_display[df_display["金额"] > 0]
    elif filter_type == "支出":
        df_display = df_display[df_display["金额"] < 0]
    
    if filter_category != "全部":
        df_display = df_display[df_display["分类"] == filter_category]
    
    # 应用排序
    if sort_by == "日期从新到旧":
        df_display = df_display.sort_values("日期", ascending=False)
    elif sort_by == "日期从旧到新":
        df_display = df_display.sort_values("日期", ascending=True)
    elif sort_by == "金额从高到低":
        df_display = df_display.sort_values("金额", ascending=False)
    
    # 格式化显示
    df_show = df_display.copy()
    df_show["金额"] = df_show["金额"].apply(lambda x: f"¥{x:,.2f}")
    df_show["日期"] = pd.to_datetime(df_show["日期"]).dt.strftime("%Y-%m-%d")
    
    # 显示表格
    st.dataframe(df_show, use_container_width=True)
    
    # 删除单条记录
    st.subheader("🗑️ 删除记录")
    with st.expander("点击展开删除选项"):
        delete_index = st.selectbox("选择要删除的记录", options=df_display.index, 
                                     format_func=lambda x: f"{df_display.loc[x, '日期']} - {df_display.loc[x, '分类']} - ¥{abs(df_display.loc[x, '金额']):.2f}")
        if st.button("删除选中的记录", type="secondary"):
            st.session_state.df = st.session_state.df.drop(delete_index).reset_index(drop=True)
            save_data(st.session_state.df)
            st.success("✅ 已删除")
            st.rerun()
else:
    st.info("📝 暂无交易记录，请在左侧添加")

# ==================== 页脚 ====================
st.markdown("---")
st.markdown(
    "<p style='text-align: center; color: #888;'>💰 记账本 | 每一笔都记得清清楚楚</p>",
    unsafe_allow_html=True
)