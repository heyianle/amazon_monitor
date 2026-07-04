### Task 12: CLI 宸ュ叿

**Files:**
- Create: `cli.py`

**Interfaces:**
- Consumes: 鎵€鏈?Agent + Services
- Produces: `cli.py` click 鍛戒护琛屽叆鍙?
- [ ] **Step 1: 鍐欏叆 cli.py**

```python
"""Amazon Monitor CLI 宸ュ叿銆?""

import asyncio
import logging

import click

from agents.base import AgentContext
from agents.scheduler import SchedulerAgent
from config import settings
from models.database import DatabaseManager
from services.store_service import StoreService
from services.url_parser import extract_asin, parse_amazon_url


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
    """Amazon Monitor - 澶欰gent鏁版嵁鐩戞帶绯荤粺"""


@cli.command()
@click.option("--url", "-u", required=True, help="浜氶┈閫婂晢鍝侀摼鎺ユ垨搴楅摵閾炬帴")
@click.option("--interval", "-i", type=int, default=360, help="閲囬泦闂撮殧锛堝垎閽燂級锛岄粯璁?60鍒嗛挓锛?灏忔椂锛?)
def add(url: str, interval: int):
    """娣诲姞鐩戞帶浠诲姟銆?""
    parsed = parse_amazon_url(url)
    ctx = create_context()

    if parsed["type"] == "product":
        asin = parsed["asin"]
        product = ctx.store_service.get_or_create_product(asin=asin, url=url)
        ctx.store_service.create_rule(product_id=product.id, interval_minutes=interval)
        click.echo(f"鉁?宸叉坊鍔犲晢鍝佺洃鎺? {asin}, 闂撮殧: {interval} 鍒嗛挓")

    elif parsed["type"] == "store":
        store = ctx.store_service.get_or_create_store(store_url=url)
        rule = ctx.store_service.create_rule(store_id=store.id, interval_minutes=interval)
        # 娉ㄦ剰锛氬簵閾轰笅鍟嗗搧 ASIN 闇€閫氳繃鎵弿鑾峰彇锛岃繖閲屽厛鍒涘缓瑙勫垯
        click.echo(f"鉁?宸叉坊鍔犲簵閾虹洃鎺? {url}, 闂撮殧: {interval} 鍒嗛挓")
        click.echo("鈿狅笍  搴楅摵鍟嗗搧鍒楄〃闇€瑕侀娆℃壂鎻忓悗鎵嶈兘閫愪釜鐩戞帶")

    else:
        click.echo("鉂?鏃犳硶璇嗗埆鐨勯摼鎺ワ紝璇锋彁渚涗簹椹€婂晢鍝佹垨搴楅摵閾炬帴")


@cli.command()
def status():
    """鏌ョ湅褰撳墠鐩戞帶鐘舵€併€?""
    ctx = create_context()
    rules = ctx.store_service.get_enabled_rules()

    if not rules:
        click.echo("褰撳墠娌℃湁娲昏穬鐨勭洃鎺ц鍒?)
        return

    click.echo(f"褰撳墠娲昏穬鐩戞帶瑙勫垯: {len(rules)} 鏉n")
    for rule in rules:
        product_info = ""
        if rule.product_id:
            product = ctx.store_service.get_product_by_id(rule.product_id)
            if product:
                product_info = f"鍟嗗搧: {product.asin} ({product.title or '鏃犳爣棰?})"
        click.echo(f"  [{rule.id}] {product_info}")
        click.echo(f"        闂撮殧: {rule.interval_minutes} 鍒嗛挓")
        click.echo(f"        鐘舵€? {'鍚敤' if rule.enabled else '绂佺敤'}")
        click.echo()


@cli.command()
@click.option("--rule-id", type=int, required=True, help="鐩戞帶瑙勫垯 ID")
def remove(rule_id: int):
    """鍒犻櫎鐩戞帶瑙勫垯銆?""
    click.echo(f"鍒犻櫎瑙勫垯 {rule_id}锛堝姛鑳藉緟瀹炵幇锛?)


@cli.command()
def daemon():
    """鍚姩鐩戞帶瀹堟姢杩涚▼銆?""
    setup_logging()
    click.echo("鍚姩 Amazon Monitor 瀹堟姢杩涚▼...")

    ctx = create_context()
    scheduler = SchedulerAgent(ctx)

    try:
        scheduler.start()
        click.echo("瀹堟姢杩涚▼宸插惎鍔紝鎸?Ctrl+C 鍋滄")
        asyncio.get_event_loop().run_forever()
    except KeyboardInterrupt:
        click.echo("\n姝ｅ湪鍋滄...")
        scheduler.stop()
        click.echo("宸插仠姝?)


if __name__ == "__main__":
    cli()
```

- [ ] **Step 2: 娴嬭瘯 CLI 鍛戒护**

```bash
cd amazon_monitor
export AMZ_LOG_LEVEL=DEBUG
python cli.py --help
python cli.py add --url "https://www.amazon.com/dp/B0DEMOASIN" --interval 60
python cli.py status
```

- [ ] **Step 3: 鎻愪氦**

```bash
git add -A
git commit -m "feat: add CLI tool with add/status/daemon commands"
```

---
