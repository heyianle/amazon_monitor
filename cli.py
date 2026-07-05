"""Amazon Monitor CLI 工具。"""

import asyncio
import logging
import sys
import io

import click

from agents.base import AgentContext
from agents.scheduler import SchedulerAgent
from config import settings
from models.database import DatabaseManager
from services.store_service import StoreService
from services.url_parser import extract_asin, parse_amazon_url


# 在 Windows 上使用 UTF-8 编码处理输出
if sys.platform == "win32":
    # 强制重新打开 stdout/stderr 为 UTF-8
    if sys.stdout.encoding != "utf-8":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    if sys.stderr.encoding != "utf-8":
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


def setup_logging():
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def create_context() -> AgentContext:
    db_manager = DatabaseManager(settings.database_url)
    db_manager.create_all()
    store_service = StoreService(db_manager)
    return AgentContext(store_service=store_service, config=settings)


@click.group()
def cli():
    """Amazon Monitor - 多Agent数据监控系统"""


@cli.command()
@click.option("--url", "-u", required=True, help="亚马逊商品链接或店铺链接")
@click.option("--interval", "-i", type=int, default=360, help="采集间隔（分钟），默认60分钟，6小时）")
def add(url: str, interval: int):
    """添加监控任务。"""
    parsed = parse_amazon_url(url)
    ctx = create_context()

    if parsed["type"] == "product":
        asin = parsed["asin"]
        product = ctx.store_service.get_or_create_product(asin=asin, url=url)
        ctx.store_service.create_rule(product_id=product.id, interval_minutes=interval)
        click.echo(f"[OK] 已添加商品监控 {asin}, 间隔: {interval} 分钟")

    elif parsed["type"] == "store":
        store = ctx.store_service.get_or_create_store(store_url=url)
        rule = ctx.store_service.create_rule(store_id=store.id, interval_minutes=interval)
        click.echo(f"[OK] 已添加店铺监控 {url}, 间隔: {interval} 分钟")
        click.echo("[INFO] 店铺商品列表需要首次扫描后才能逐个监控")

    else:
        click.echo("[WARN] 无法识别的链接，请提供亚马逊商品或店铺链接")


@cli.command()
def status():
    """查看当前监控状态。"""
    ctx = create_context()
    rules = ctx.store_service.get_enabled_rules()

    if not rules:
        click.echo("当前没有活跃的监控规则")
        return

    click.echo(f"当前活跃监控规则: {len(rules)} 条\n")
    for rule in rules:
        product_info = ""
        if rule.product_id:
            product = ctx.store_service.get_product_by_id(rule.product_id)
            if product:
                product_info = f"商品: {product.asin} ({product.title or '无标题'})"
        click.echo(f"  [{rule.id}] {product_info}")
        click.echo(f"        间隔: {rule.interval_minutes} 分钟")
        click.echo(f"        状态: {'启用' if rule.enabled else '禁用'}")
        click.echo()


@cli.command()
@click.option("--rule-id", type=int, required=True, help="监控规则 ID")
def remove(rule_id: int):
    """删除监控规则。"""
    ctx = create_context()
    with ctx.store_service.db.session() as session:
        from models.tables import MonitorRule
        rule = session.query(MonitorRule).filter_by(id=rule_id).first()
        if not rule:
            click.echo(f"[ERROR] 未找到规则 ID: {rule_id}")
            return
        rule.enabled = False
        session.commit()
        click.echo(f"[OK] 已禁用规则 {rule_id}")


@cli.command()
def daemon():
    """启动监控守护进程。"""
    setup_logging()
    click.echo("启动 Amazon Monitor 守护进程...")

    ctx = create_context()
    scheduler = SchedulerAgent(ctx)

    try:
        scheduler.start()
        click.echo("守护进程已启动，按 Ctrl+C 停止")
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_forever()
    except KeyboardInterrupt:
        click.echo("\n正在停止...")
        scheduler.stop()
        click.echo("已停止")


if __name__ == "__main__":
    cli()
