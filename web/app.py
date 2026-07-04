"""Amazon Monitor — Streamlit Web 管理界面。"""

import sys
from pathlib import Path

# 将项目根目录加入 sys.path，确保 streamlit run 能找到模块
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

import streamlit as st
import pandas as pd

from config import settings
from models.database import DatabaseManager
from models.tables import Product, ProductSnapshot, ChangeEvent, MonitorRule, Store
from services.store_service import StoreService
from services.url_parser import parse_amazon_url

# ── 页面配置 ─────────────────────────────────────────────
st.set_page_config(
    page_title="Amazon Monitor",
    page_icon="📦",
    layout="wide",
)

# ── 数据库初始化 ──────────────────────────────────────────
@st.cache_resource
def get_service():
    db = DatabaseManager(settings.database_url)
    db.create_all()
    return StoreService(db)


service = get_service()


# ── 辅助函数 ──────────────────────────────────────────────
def load_products() -> list:
    with service.db.session() as session:
        return session.query(Product).order_by(Product.created_at.desc()).all()


def load_rules() -> list:
    return service.get_enabled_rules()


def load_recent_events(limit: int = 50) -> list:
    with service.db.session() as session:
        return (
            session.query(ChangeEvent)
            .order_by(ChangeEvent.created_at.desc())
            .limit(limit)
            .all()
        )


def load_latest_snapshot(product_id: int):
    return service.get_latest_snapshot(product_id)


# ── 侧边栏导航 ───────────────────────────────────────────
st.sidebar.title("📦 Amazon Monitor")
st.sidebar.caption("多 Agent 数据监控系统")

page = st.sidebar.radio(
    "导航",
    ["📊 仪表盘", "📋 商品列表", "📝 变化记录", "➕ 添加监控"],
)

st.sidebar.divider()

# 在侧边栏底部显示简单状态
rules = load_rules()
products = load_products()
st.sidebar.metric("活跃规则", len(rules))
st.sidebar.metric("监控商品", len(products))


# ═══════════════════════════════════════════════════════════
# 页面：仪表盘
# ═══════════════════════════════════════════════════════════
if page == "📊 仪表盘":
    st.title("📊 仪表盘")

    col1, col2, col3 = st.columns(3)
    col1.metric("📋 监控规则", len(rules))
    col2.metric("📦 监控商品", len(products))
    col3.metric("🔄 最近变化", len(load_recent_events(5)))

    st.divider()

    # 最近变化
    st.subheader("🔄 最近变化事件")
    events = load_recent_events(20)
    if events:
        rows = []
        for e in events:
            p = service.get_product_by_id(e.product_id)
            rows.append({
                "时间": str(e.created_at)[:19],
                "商品": p.asin if p else f"ID:{e.product_id}",
                "类型": e.event_type,
                "字段": e.field_name,
                "旧值": (e.old_value or "-")[:30],
                "新值": (e.new_value or "-")[:30],
            })
        st.dataframe(pd.DataFrame(rows), width='stretch', hide_index=True)
    else:
        st.info("暂无变化事件 — 启动 daemon 后会自动采集和检测。")

    st.divider()

    # 活跃规则列表
    st.subheader("📋 活跃监控规则")
    if rules:
        rows = []
        for r in rules:
            info = ""
            if r.product_id:
                p = service.get_product_by_id(r.product_id)
                info = p.asin if p else f"商品#{r.product_id}"
            elif r.store_id:
                info = f"店铺#{r.store_id}"
            rows.append({
                "ID": r.id,
                "目标": info,
                "间隔": f"{r.interval_minutes} 分钟",
                "状态": "✅ 启用" if r.enabled else "⛔ 禁用",
            })
        st.dataframe(pd.DataFrame(rows), width='stretch', hide_index=True)
    else:
        st.info("还没有监控规则 — 在「➕ 添加监控」页面添加吧。")

    st.divider()
    st.caption("💡 提示：启动 `python cli.py daemon` 后系统会自动采集数据。")


# ═══════════════════════════════════════════════════════════
# 页面：商品列表
# ═══════════════════════════════════════════════════════════
elif page == "📋 商品列表":
    st.title("📋 商品列表")

    if not products:
        st.info("还没有商品数据 — 添加监控后，启动 daemon 自动采集。")
    else:
        for p in products:
            with st.container(border=True):
                cols = st.columns([3, 1])
                with cols[0]:
                    st.markdown(f"**{p.title or '无标题'}**")
                    st.caption(f"ASIN: `{p.asin}` | URL: {p.url[:60]}...")
                with cols[1]:
                    st.caption(f"添加于 {str(p.created_at)[:19]}")

                snap = load_latest_snapshot(p.id)
                if snap:
                    c1, c2, c3, c4, c5 = st.columns(5)
                    c1.metric("💰 价格", f"{snap.currency or '$'}{snap.price}" if snap.price else "-")
                    c2.metric("📦 库存", snap.stock_status or "-")
                    c3.metric("🏆 BSR", f"#{snap.bsr}" if snap.bsr else "-")
                    c4.metric("⭐ 评分", f"{snap.rating} ({snap.review_count})" if snap.rating else "-")
                    c5.caption(f"采集于 {str(snap.snapshot_time)[:19]}")
                else:
                    st.info("⏳ 尚未采集数据")


# ═══════════════════════════════════════════════════════════
# 页面：变化记录
# ═══════════════════════════════════════════════════════════
elif page == "📝 变化记录":
    st.title("📝 变化记录")

    events = load_recent_events(100)
    if not events:
        st.info("暂无变化记录。")
    else:
        rows = []
        for e in events:
            p = service.get_product_by_id(e.product_id)
            asin = p.asin if p else f"ID:{e.product_id}"

            # 类型标记
            type_emoji = {
                "price_change": "💰",
                "stock_change": "📦",
                "bsr_change": "🏆",
                "rating_change": "⭐",
                "review_change": "💬",
                "listing_change": "📄",
            }
            emoji = type_emoji.get(e.event_type, "🔄")

            rows.append({
                "时间": str(e.created_at)[:19],
                "商品": asin,
                "变化": f"{emoji} {e.event_type}",
                "字段": e.field_name or "-",
                "旧值": (e.old_value or "-")[:40],
                "新值": (e.new_value or "-")[:40],
            })

        df = pd.DataFrame(rows)

        # 筛选器
        col1, col2 = st.columns(2)
        with col1:
            type_filter = st.multiselect(
                "筛选变化类型",
                options=df["变化"].unique(),
                default=[],
            )
        with col2:
            search = st.text_input("搜索 ASIN", placeholder="输入 ASIN 过滤")

        filtered = df.copy()
        if type_filter:
            filtered = filtered[filtered["变化"].isin(type_filter)]
        if search:
            filtered = filtered[filtered["商品"].str.contains(search, case=False)]

        st.dataframe(filtered, width='stretch', hide_index=True)
        st.caption(f"显示 {len(filtered)} / 共 {len(events)} 条记录")


# ═══════════════════════════════════════════════════════════
# 页面：添加监控
# ═══════════════════════════════════════════════════════════
elif page == "➕ 添加监控":
    st.title("➕ 添加监控规则")

    with st.form("add_rule", clear_on_submit=True):
        url = st.text_input(
            "亚马逊链接",
            placeholder="https://www.amazon.com/dp/B0XXXXX 或店铺链接",
            help="支持商品链接 (/dp/ASIN) 或店铺链接 (/stores/page/...)",
        )

        interval = st.number_input(
            "采集间隔（分钟）",
            min_value=30,
            max_value=43200,
            value=360,
            step=30,
            help="建议：普通商品 360（6小时），高关注商品 60（1小时）",
        )

        submitted = st.form_submit_button("✅ 添加", type="primary", width='stretch')

        if submitted:
            if not url:
                st.error("请输入亚马逊链接")
            else:
                parsed = parse_amazon_url(url)

                if parsed["type"] == "product":
                    asin = parsed["asin"]
                    product = service.get_or_create_product(asin=asin, url=url)
                    service.create_rule(product_id=product.id, interval_minutes=interval)
                    st.success(f"✅ 已添加商品监控 `{asin}`，每 {interval} 分钟采集一次")

                elif parsed["type"] == "store":
                    store = service.get_or_create_store(store_url=url)
                    service.create_rule(store_id=store.id, interval_minutes=interval)
                    st.success(f"✅ 已添加店铺监控，每 {interval} 分钟采集一次")
                    st.info("💡 店铺商品列表需要首次扫描后才能逐个监控")

                else:
                    st.error("❌ 无法识别的链接，请提供亚马逊商品或店铺链接")

    st.divider()

    # 现有规则快速删除
    st.subheader("管理现有规则")
    existing = load_rules()
    if existing:
        rule_ids = [f"#{r.id}" for r in existing]
        selected = st.selectbox("选择要禁用的规则", rule_ids)
        if st.button("禁用选中规则", type="secondary"):
            rid = int(selected[1:])
            with service.db.session() as session:
                rule = session.query(MonitorRule).filter_by(id=rid).first()
                if rule:
                    rule.enabled = False
                    session.commit()
                    st.success(f"已禁用规则 #{rid}")
                    st.rerun()
    else:
        st.caption("暂无活跃规则")
