import argparse
import asyncio
import logging
import time
from typing import List, Optional

from config import get_settings
from collectors.collector_ats import run_ats_collector
from collectors.collector_google_rss import run_google_rss_collector
from collectors.collector_imap import run_imap_collector
from collectors.collector_jobspy import run_jobspy_collector
from collectors.collector_mass_hiring import run_mass_hiring_collector
from collectors.collector_portals import run_portals_collector
from collectors.collector_startups import run_startups_collector
from collectors.collector_telegram_web import run_telegram_web_collector
from collectors.collector_telethon import run_telethon_collector
from pipeline.models import ClassifiedOpportunity, RawOpportunity
from pipeline.publisher import BackendPublisher
from pipeline.stage1_regex import passes_stage1_filter
from pipeline.stage2_llm import LLMClassifier

settings = get_settings()
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("ingestor.main")


async def normalization_worker(queue: asyncio.Queue, stop_event: Optional[asyncio.Event] = None) -> None:
    classifier = LLMClassifier()
    publisher = BackendPublisher()
    batch: List[tuple[RawOpportunity, ClassifiedOpportunity]] = []
    last_flush = time.monotonic()

    while True:
        try:
            try:
                raw: RawOpportunity = await asyncio.wait_for(queue.get(), timeout=2.0)
                passed, reason = passes_stage1_filter(raw)
                if passed:
                    classified = await classifier.classify(raw)
                    if classified.mca_eligible:
                        batch.append((raw, classified))
                    else:
                        logger.debug("Stage 2 dropped (not MCA eligible): %s", raw.title)
                else:
                    logger.debug("Stage 1 dropped (%s): %s", reason, raw.title)
                queue.task_done()
            except asyncio.TimeoutError:
                pass

            now = time.monotonic()
            should_flush = bool(batch) and (
                len(batch) >= 3
                or (now - last_flush) >= 2.0
                or (stop_event is not None and stop_event.is_set() and queue.empty())
            )
            if should_flush:
                t_pub = time.monotonic()
                try:
                    res = await publisher.publish_batch(batch)
                    dur_ms = int((time.monotonic() - t_pub) * 1000)
                    logger.info(
                        "Published batch: created=%s merged=%s skipped=%s",
                        res.get("created"),
                        res.get("merged"),
                        res.get("skipped_not_eligible"),
                    )
                    await publisher.log_run(
                        source_name="PipelineBatch",
                        status="SUCCESS",
                        raw_count=len(batch),
                        stage1_passed=len(batch),
                        stage2_eligible=res.get("created", 0) + res.get("merged", 0),
                        merged_count=res.get("merged", 0),
                        duration_ms=dur_ms,
                    )
                except Exception as exc:
                    logger.error("Failed to publish batch to backend: %s", exc)
                finally:
                    batch.clear()
                    last_flush = time.monotonic()

            if stop_event is not None and stop_event.is_set() and queue.empty() and not batch:
                logger.info("One-shot normalization worker finished flushing.")
                return

        except Exception as exc:
            logger.error("Normalization worker error: %s", exc)
            await asyncio.sleep(2.0)


async def main(once: bool = False) -> None:
    queue: asyncio.Queue = asyncio.Queue(maxsize=2000)
    stop_event = asyncio.Event() if once else None
    logger.info("Starting GetHired Ingestion Engine (once=%s)...", once)

    worker_task = asyncio.create_task(
        normalization_worker(queue, stop_event=stop_event),
        name="normalization_worker",
    )
    collector_tasks = [
        asyncio.create_task(run_jobspy_collector(queue), name="collector_jobspy"),
        asyncio.create_task(run_ats_collector(queue), name="collector_ats"),
        asyncio.create_task(run_google_rss_collector(queue), name="collector_google_rss"),
        asyncio.create_task(run_portals_collector(queue), name="collector_portals"),
        asyncio.create_task(run_startups_collector(queue), name="collector_startups"),
        asyncio.create_task(run_mass_hiring_collector(queue), name="collector_mass_hiring"),
        asyncio.create_task(run_telegram_web_collector(queue), name="collector_telegram_web"),
    ]
    if not once:
        collector_tasks.extend(
            [
                asyncio.create_task(run_telethon_collector(queue), name="collector_telethon"),
                asyncio.create_task(run_imap_collector(queue), name="collector_imap"),
            ]
        )

    if not once:
        await asyncio.gather(worker_task, *collector_tasks, return_exceptions=True)
        return

    # In --once (GitHub Actions cron) mode: let collectors run initial sweep, then drain & exit
    await asyncio.sleep(75)
    for t in collector_tasks:
        t.cancel()
    await asyncio.gather(*collector_tasks, return_exceptions=True)

    assert stop_event is not None
    stop_event.set()
    try:
        await asyncio.wait_for(worker_task, timeout=120)
    except asyncio.TimeoutError:
        logger.warning("One-shot worker reached 120s drain timeout; exiting cleanly.")
        worker_task.cancel()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="GetHired Ingestion Engine")
    parser.add_argument("--once", action="store_true", help="Run one full ingestion sweep and exit")
    args = parser.parse_args()
    asyncio.run(main(once=args.once))
