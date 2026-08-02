import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../api/client";

type Decision = "keep" | "donate" | "reinvent";
type UserOutcome = "kept" | "donated" | "remodeled" | null;

type Rec = {
  item_id: string;
  name: string;
  decision: Decision;
  reason: string;
  days_since_worn: number | null;
  excluded: boolean;
  user_outcome: UserOutcome;
};

type Idea = {
  difficulty: "no_sewing" | "beginner_diy" | "major_alteration";
  title: string;
  instructions: string[];
  materials: string[];
  why_it_works: string;
};

type Job = {
  id: string;
  kind: string;
  status: "queued" | "processing" | "retrying" | "completed" | "failed";
  result: {
    garment_summary: string;
    recommendations: Idea[];
  } | null;
  attempts: number;
  error: string | null;
};

type ActiveJob = {
  itemId: string;
  jobId: string;
  recommendationId: string;
};

const styles = ["minimalist", "streetwear", "feminine", "modest", "y2k"];

function difficultyLabel(value: Idea["difficulty"]) {
  if (value === "no_sewing") return "No Sewing";
  if (value === "beginner_diy") return "Beginner DIY";
  return "Major Alteration";
}

export function ReinventPage() {
  const client = useQueryClient();
  const [active, setActive] = useState<ActiveJob | null>(null);
  const [requestedItemId, setRequestedItemId] = useState<string | null>(null);
  const [style, setStyle] = useState("minimalist");
  const [remodeled, setRemodeled] = useState<Set<string>>(new Set());

  const recommendations = useQuery({
    queryKey: ["recommendations"],
    queryFn: () => api<Rec[]>("/recommendations"),
  });

  const outcome = useMutation({
    mutationFn: ({ itemId, action }: { itemId: string; action: "keep" | "donate" }) =>
      api<{ recommendation_id: string; item_id: string; outcome: "kept" | "donated" }>(
        `/recommendations/${itemId}/outcome`,
        {
          method: "POST",
          body: JSON.stringify({ action }),
        },
      ),
    onSuccess: () => client.invalidateQueries({ queryKey: ["recommendations"] }),
  });

  const unmarkDonation = useMutation({
    mutationFn: (itemId: string) =>
      api<void>(`/recommendations/${itemId}/donation`, {
        method: "DELETE",
      }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["recommendations"] }),
  });

  const run = useMutation({
    mutationFn: (itemId: string) =>
      api<{ job_id: string; recommendation_id: string; status: string }>(
        `/recommendations/${itemId}/reinvent`,
        {
          method: "POST",
          headers: { "Idempotency-Key": crypto.randomUUID() },
          body: JSON.stringify({ target_style: style }),
        },
      ),
    onSuccess: (data, itemId) => {
      setActive({
        itemId,
        jobId: data.job_id,
        recommendationId: data.recommendation_id,
      });
    },
  });

  const startReinvention = (itemId: string) => {
    run.reset();
    setRequestedItemId(itemId);
    setActive(null);
    run.mutate(itemId);
  };

  const job = useQuery({
    queryKey: ["job", active?.jobId],
    queryFn: () => api<Job>(`/jobs/${active!.jobId}`),
    enabled: Boolean(active),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "completed" || status === "failed" ? false : 1000;
    },
  });

  const markRemodeled = useMutation({
    mutationFn: ({ itemId, recommendationId }: { itemId: string; recommendationId: string }) =>
      api(`/items/${itemId}/remodel`, {
        method: "POST",
        body: JSON.stringify({ recommendation_id: recommendationId }),
      }),
    onSuccess: (_, variables) => {
      setRemodeled((current) => new Set(current).add(variables.itemId));
      client.invalidateQueries({ queryKey: ["recommendations"] });
      client.invalidateQueries({ queryKey: ["insights"] });
    },
  });

  if (recommendations.isPending) return <p>Reviewing your wardrobe…</p>;
  if (recommendations.isError) {
    return <p className="error">{recommendations.error.message}</p>;
  }

  const donationCandidates = recommendations.data.filter(
    (row) => !row.excluded && row.decision === "donate",
  );
  const reinventionCandidates = recommendations.data.filter(
    (row) => !row.excluded && row.decision === "reinvent",
  );
  const keepItems = recommendations.data.filter(
    (row) => row.excluded || row.decision === "keep",
  );

  const renderIdeas = (row: Rec) => {
    const isRequested = requestedItemId === row.item_id;
    const isActive = active?.itemId === row.item_id;

    if (!isRequested && !isActive) return null;

    // This error used to be invisible because active was only set after a
    // successful POST. Showing it here makes 409/429/500 failures actionable.
    if (isRequested && run.isError) {
      return (
        <div className="job-status error-panel">
          <strong>Could not start reinvention.</strong>
          <span>{run.error.message}</span>
          <button onClick={() => startReinvention(row.item_id)}>Try again</button>
        </div>
      );
    }

    if (isRequested && run.isPending) {
      return <p className="job-status">Creating reinvention job…</p>;
    }

    if (!isActive) return null;

    if (job.isError) {
      return (
        <div className="job-status error-panel">
          <strong>Could not check the AI job.</strong>
          <span>{job.error.message}</span>
          <button className="secondary-button" onClick={() => job.refetch()}>
            Retry status check
          </button>
        </div>
      );
    }

    if (!job.data) {
      return <p className="job-status">Starting reinvention job…</p>;
    }

    if (["queued", "processing", "retrying"].includes(job.data.status)) {
      return (
        <div className="job-status">
          <strong>
            {job.data.status === "queued"
              ? "Queued for the AI worker…"
              : job.data.status === "retrying"
                ? "The worker hit an error and is retrying…"
                : "Analyzing the garment…"}
          </strong>
          <span>
            Status: {job.data.status} · attempts: {job.data.attempts}
          </span>
          {job.data.error && <span className="error">Last error: {job.data.error}</span>}
          <button className="secondary-button" onClick={() => job.refetch()}>
            Refresh status
          </button>
        </div>
      );
    }

    if (job.data.status === "failed") {
      return (
        <div className="job-status error-panel">
          <strong>Reinvention failed.</strong>
          <span>{job.data.error || "The worker did not return a result."}</span>
          <button onClick={() => startReinvention(row.item_id)}>Try again</button>
        </div>
      );
    }

    if (job.data.status !== "completed" || !job.data.result) {
      return (
        <div className="job-status error-panel">
          <strong>The job completed without usable recommendations.</strong>
          <button onClick={() => startReinvention(row.item_id)}>Generate again</button>
        </div>
      );
    }

    return (
      <div className="ideas">
        <div className="idea-summary">
          <strong>Garment analysis</strong>
          <p>{job.data.result.garment_summary}</p>
        </div>

        <div className="idea-grid">
          {job.data.result.recommendations.map((idea) => (
            <article className="idea-card" key={idea.difficulty}>
              <span className="pill reinvent">{difficultyLabel(idea.difficulty)}</span>
              <h4>{idea.title}</h4>
              <p>{idea.why_it_works}</p>

              <strong>Steps</strong>
              <ol>
                {idea.instructions.map((instruction) => (
                  <li key={instruction}>{instruction}</li>
                ))}
              </ol>

              {idea.materials.length > 0 && (
                <p>
                  <strong>Materials:</strong> {idea.materials.join(", ")}
                </p>
              )}
            </article>
          ))}
        </div>

        {markRemodeled.isError && active?.itemId === row.item_id && (
          <p className="error">{markRemodeled.error.message}</p>
        )}

        {remodeled.has(row.item_id) || row.user_outcome === "remodeled" ? (
          <strong className="success-text">Marked as remodeled.</strong>
        ) : (
          <button
            disabled={markRemodeled.isPending}
            onClick={() =>
              markRemodeled.mutate({
                itemId: row.item_id,
                recommendationId: active.recommendationId,
              })
            }
          >
            Mark as remodeled
          </button>
        )}
      </div>
    );
  };

  const itemStatus = (row: Rec) => {
    if (row.user_outcome === "donated") {
      return <span className="decision-state donate-state">Marked for donation</span>;
    }
    if (row.user_outcome === "kept") {
      return <span className="decision-state keep-state">Kept for now</span>;
    }
    if (row.user_outcome === "remodeled") {
      return <span className="decision-state reinvent-state">Remodeled</span>;
    }
    return null;
  };

  const donationButton = (row: Rec) => {
    if (row.user_outcome === "donated") {
      return (
        <button
          className="secondary-button"
          disabled={unmarkDonation.isPending}
          onClick={() => unmarkDonation.mutate(row.item_id)}
        >
          Unmark donation
        </button>
      );
    }

    return (
      <button
        disabled={outcome.isPending}
        onClick={() => outcome.mutate({ itemId: row.item_id, action: "donate" })}
      >
        Donate
      </button>
    );
  };

  return (
    <section>
      <div className="page-head">
        <div>
          <p className="eyebrow">DONATE OR REINVENT</p>
          <h1>Give underused clothes a deliberate next step.</h1>
          <p className="page-copy">
            The rules flag clothes based on wear history. You decide whether to keep them,
            donate them, or try an AI-assisted redesign first.
          </p>
        </div>

        <label className="style-picker">
          Reinvention style
          <select value={style} onChange={(event) => setStyle(event.target.value)}>
            {styles.map((value) => (
              <option value={value} key={value}>
                {value === "y2k" ? "Y2K" : value}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="decision-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">90+ DAYS</p>
            <h2>Donation review</h2>
          </div>
          <span>{donationCandidates.length} items</span>
        </div>

        {donationCandidates.length === 0 ? (
          <p className="empty-state">Nothing currently needs a donation review.</p>
        ) : (
          <div className="review-list">
            {donationCandidates.map((row) => (
              <article className="review-card" key={row.item_id}>
                <div className="review-copy">
                  <div className="review-meta">
                    <span className="pill donate">Donate candidate</span>
                    {itemStatus(row)}
                  </div>
                  <h3>{row.name}</h3>
                  <p>{row.reason}</p>

                  <div className="review-actions">
                    {donationButton(row)}
                    <button
                      className="secondary-button"
                      disabled={run.isPending}
                      onClick={() => startReinvention(row.item_id)}
                    >
                      Try Reinvent
                    </button>
                    <button
                      className="link-button"
                      disabled={outcome.isPending}
                      onClick={() => outcome.mutate({ itemId: row.item_id, action: "keep" })}
                    >
                      Keep for now
                    </button>
                  </div>

                  {renderIdeas(row)}
                </div>
              </article>
            ))}
          </div>
        )}
      </div>

      <div className="decision-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">60–89 DAYS</p>
            <h2>Try reinventing first</h2>
          </div>
          <span>{reinventionCandidates.length} items</span>
        </div>

        {reinventionCandidates.length === 0 ? (
          <p className="empty-state">No garments are currently in the reinvention window.</p>
        ) : (
          <div className="review-list">
            {reinventionCandidates.map((row) => (
              <article className="review-card" key={row.item_id}>
                <div className="review-copy">
                  <div className="review-meta">
                    <span className="pill reinvent">Reinvent candidate</span>
                    {itemStatus(row)}
                  </div>
                  <h3>{row.name}</h3>
                  <p>{row.reason}</p>

                  <div className="review-actions">
                    <button
                      disabled={run.isPending}
                      onClick={() => startReinvention(row.item_id)}
                    >
                      Generate reinvention ideas
                    </button>
                    {donationButton(row)}
                    <button
                      className="link-button"
                      disabled={outcome.isPending}
                      onClick={() => outcome.mutate({ itemId: row.item_id, action: "keep" })}
                    >
                      Keep for now
                    </button>
                  </div>

                  {renderIdeas(row)}
                </div>
              </article>
            ))}
          </div>
        )}
      </div>

      <details className="keep-section">
        <summary>Not currently flagged ({keepItems.length})</summary>
        <div className="review-list compact-review-list">
          {keepItems.map((row) => (
            <article className="review-card" key={row.item_id}>
              <div className="review-copy">
                <div className="review-meta">
                  <span className="pill keep">Keep</span>
                  {itemStatus(row)}
                </div>
                <h3>{row.name}</h3>
                <p>{row.reason}</p>
              </div>
            </article>
          ))}
        </div>
      </details>

      {outcome.isError && <p className="error">Decision failed: {outcome.error.message}</p>}
      {unmarkDonation.isError && (
        <p className="error">Could not unmark donation: {unmarkDonation.error.message}</p>
      )}
    </section>
  );
}
