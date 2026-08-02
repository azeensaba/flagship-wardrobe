from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class InsightsQueries:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def summary(
        self,
        user_id: UUID,
        days: int,
    ) -> dict[str, object]:
        """
        High-level wardrobe statistics for the selected period.

        Returns:
        - number of active clothing items
        - number of active items worn during the period
        - total wear events during the period
        - wardrobe utilization percentage
        """

        since = datetime.now(UTC) - timedelta(days=days)

        result = await self.db.execute(
            text(
                """
                WITH active_items AS (
                    SELECT id
                    FROM clothing_items
                    WHERE user_id = :user_id
                      AND is_archived = false
                ),
                worn_items AS (
                    SELECT DISTINCT w.item_id
                    FROM wear_events w
                    JOIN active_items a
                      ON a.id = w.item_id
                    WHERE w.user_id = :user_id
                      AND w.worn_at >= :since
                )
                SELECT
                    (
                        SELECT COUNT(*)
                        FROM active_items
                    ) AS total_items,

                    (
                        SELECT COUNT(*)
                        FROM worn_items
                    ) AS worn_items,

                    (
                        SELECT COUNT(*)
                        FROM wear_events w
                        JOIN active_items a
                          ON a.id = w.item_id
                        WHERE w.user_id = :user_id
                          AND w.worn_at >= :since
                    ) AS wears
                """
            ),
            {
                "user_id": user_id,
                "since": since,
            },
        )

        row = result.mappings().one()

        total_items = int(row["total_items"] or 0)
        worn_items = int(row["worn_items"] or 0)
        wears = int(row["wears"] or 0)

        utilization = (
            round((worn_items / total_items) * 100, 1)
            if total_items > 0
            else 0.0
        )

        return {
            "period_days": days,
            "total_items": total_items,
            "worn_items": worn_items,
            "wears": wears,
            "utilization": utilization,
        }

    async def wear_rankings(
        self,
        user_id: UUID,
        days: int,
    ) -> list[dict[str, object]]:
        """
        Return active wardrobe items ranked by number of wears
        during the selected period.
        """

        since = datetime.now(UTC) - timedelta(days=days)

        result = await self.db.execute(
            text(
                """
                SELECT
                    c.id,
                    c.name,
                    c.category,
                    COUNT(w.id) AS wear_count,
                    MAX(w.worn_at) AS last_worn_at
                FROM clothing_items c
                LEFT JOIN wear_events w
                    ON w.item_id = c.id
                   AND w.user_id = :user_id
                   AND w.worn_at >= :since
                WHERE c.user_id = :user_id
                  AND c.is_archived = false
                GROUP BY
                    c.id,
                    c.name,
                    c.category
                ORDER BY
                    wear_count DESC,
                    c.name ASC
                """
            ),
            {
                "user_id": user_id,
                "since": since,
            },
        )

        rows = result.mappings().all()

        return [dict(row) for row in rows]

    async def dormant(
        self,
        user_id: UUID,
        days: int = 90,
    ) -> list[dict[str, object]]:
        """
        Find active items that have never been worn or have not
        been worn within the specified number of days.
        """

        since = datetime.now(UTC) - timedelta(days=days)

        result = await self.db.execute(
            text(
                """
                SELECT
                    c.id,
                    c.name,
                    c.category,
                    MAX(w.worn_at) AS last_worn_at
                FROM clothing_items c
                LEFT JOIN wear_events w
                    ON w.item_id = c.id
                   AND w.user_id = :user_id
                WHERE c.user_id = :user_id
                  AND c.is_archived = false
                GROUP BY
                    c.id,
                    c.name,
                    c.category
                HAVING
                    MAX(w.worn_at) IS NULL
                    OR MAX(w.worn_at) < :since
                ORDER BY
                    last_worn_at ASC NULLS FIRST,
                    c.name ASC
                """
            ),
            {
                "user_id": user_id,
                "since": since,
            },
        )

        rows = result.mappings().all()

        return [dict(row) for row in rows]

    async def categories(
        self,
        user_id: UUID,
        days: int,
    ) -> list[dict[str, object]]:
        """
        Calculate usage statistics grouped by clothing category.
        """

        since = datetime.now(UTC) - timedelta(days=days)

        result = await self.db.execute(
            text(
                """
                SELECT
                    c.category,
                    COUNT(DISTINCT c.id) AS items,
                    COUNT(w.id) AS wears,
                    COUNT(DISTINCT w.item_id) AS used_items
                FROM clothing_items c
                LEFT JOIN wear_events w
                    ON w.item_id = c.id
                   AND w.user_id = :user_id
                   AND w.worn_at >= :since
                WHERE c.user_id = :user_id
                  AND c.is_archived = false
                GROUP BY c.category
                ORDER BY c.category ASC
                """
            ),
            {
                "user_id": user_id,
                "since": since,
            },
        )

        rows = result.mappings().all()

        categories: list[dict[str, object]] = []

        for row in rows:
            items = int(row["items"] or 0)
            used_items = int(row["used_items"] or 0)
            wears = int(row["wears"] or 0)

            utilization = (
                round((used_items / items) * 100, 1)
                if items > 0
                else 0.0
            )

            categories.append(
                {
                    "category": row["category"],
                    "items": items,
                    "wears": wears,
                    "used_items": used_items,
                    "utilization": utilization,
                }
            )

        return categories

    async def average_interval_days(
        self,
        user_id: UUID,
    ) -> float | None:
        """
        Calculate the average number of days between consecutive
        wears of the same garment.
        """

        result = await self.db.execute(
            text(
                """
                WITH ordered_wears AS (
                    SELECT
                        item_id,
                        worn_at,
                        LAG(worn_at) OVER (
                            PARTITION BY item_id
                            ORDER BY worn_at
                        ) AS previous_worn_at
                    FROM wear_events
                    WHERE user_id = :user_id
                ),
                intervals AS (
                    SELECT
                        EXTRACT(
                            EPOCH FROM (
                                worn_at - previous_worn_at
                            )
                        ) / 86400.0 AS interval_days
                    FROM ordered_wears
                    WHERE previous_worn_at IS NOT NULL
                )
                SELECT AVG(interval_days) AS average_interval
                FROM intervals
                """
            ),
            {
                "user_id": user_id,
            },
        )

        value = result.scalar_one_or_none()

        if value is None:
            return None

        return round(float(value), 1)

    async def cost_per_wear(
        self,
        user_id: UUID,
    ) -> list[dict[str, object]]:
        """
        Calculate lifetime cost per wear for items that have
        a purchase price.
        """

        result = await self.db.execute(
            text(
                """
                SELECT
                    c.id,
                    c.name,
                    c.category,
                    c.purchase_price,
                    COUNT(w.id) AS wear_count,
                    CASE
                        WHEN COUNT(w.id) > 0
                        THEN ROUND(
                            c.purchase_price / COUNT(w.id),
                            2
                        )
                        ELSE NULL
                    END AS cost_per_wear
                FROM clothing_items c
                LEFT JOIN wear_events w
                    ON w.item_id = c.id
                   AND w.user_id = :user_id
                WHERE c.user_id = :user_id
                  AND c.is_archived = false
                  AND c.purchase_price IS NOT NULL
                GROUP BY
                    c.id,
                    c.name,
                    c.category,
                    c.purchase_price
                ORDER BY
                    cost_per_wear DESC NULLS FIRST,
                    c.name ASC
                """
            ),
            {
                "user_id": user_id,
            },
        )

        rows = result.mappings().all()

        return [dict(row) for row in rows]

    async def remodel_outcomes(
        self,
        user_id: UUID,
        window_days: int = 90,
    ) -> list[dict[str, object]]:
        """
        Compare wear counts before and after each remodel event.

        Example:

        Before remodel:
            1 wear in previous 90 days

        After remodel:
            7 wears in following 90 days

        Improvement:
            +6 wears
        """

        result = await self.db.execute(
            text(
                """
                SELECT
                    r.id AS remodel_event_id,
                    r.item_id,
                    r.recommendation_id,
                    c.name,
                    r.remodeled_at,

                    LEAST(
                        :window_days,
                        GREATEST(
                            0,
                            FLOOR(
                                EXTRACT(
                                    EPOCH FROM (
                                        NOW() - r.remodeled_at
                                    )
                                ) / 86400
                            )
                        )
                    )::int AS observed_after_days,

                    (
                        SELECT COUNT(*)
                        FROM wear_events before_wear
                        WHERE before_wear.user_id = :user_id
                          AND before_wear.item_id = r.item_id
                          AND before_wear.worn_at >=
                              r.remodeled_at
                              - make_interval(
                                    days => :window_days
                                )
                          AND before_wear.worn_at
                              < r.remodeled_at
                    ) AS before_wears,

                    (
                        SELECT COUNT(*)
                        FROM wear_events after_wear
                        WHERE after_wear.user_id = :user_id
                          AND after_wear.item_id = r.item_id
                          AND after_wear.worn_at
                              >= r.remodeled_at
                          AND after_wear.worn_at <
                              LEAST(
                                  NOW(),
                                  r.remodeled_at
                                  + make_interval(
                                        days => :window_days
                                    )
                              )
                    ) AS after_wears

                FROM remodel_events r
                JOIN clothing_items c
                    ON c.id = r.item_id
                WHERE r.user_id = :user_id
                  AND c.user_id = :user_id
                ORDER BY r.remodeled_at DESC
                """
            ),
            {
                "user_id": user_id,
                "window_days": window_days,
            },
        )

        rows = result.mappings().all()

        outcomes: list[dict[str, object]] = []

        for row in rows:
            before_wears = int(row["before_wears"] or 0)
            after_wears = int(row["after_wears"] or 0)

            outcomes.append(
                {
                    **dict(row),
                    "before_wears": before_wears,
                    "after_wears": after_wears,
                    "improvement": after_wears - before_wears,
                }
            )

        return outcomes

    async def recommendation_success_rate(
        self,
        user_id: UUID,
    ) -> dict[str, object]:
        """
        Measure remodel success after a full 90-day observation
        period.

        A remodel counts as successful when the item was worn more
        often during the 90 days after remodeling than during the
        90 days before remodeling.
        """

        outcomes = await self.remodel_outcomes(
            user_id=user_id,
            window_days=90,
        )

        evaluated = [
            outcome
            for outcome in outcomes
            if int(outcome["observed_after_days"]) >= 90
        ]

        successful = [
            outcome
            for outcome in evaluated
            if int(outcome["after_wears"])
            > int(outcome["before_wears"])
        ]

        rate = (
            round(
                (len(successful) / len(evaluated)) * 100,
                1,
            )
            if evaluated
            else None
        )

        return {
            "evaluated": len(evaluated),
            "successful": len(successful),
            "rate": rate,
        }