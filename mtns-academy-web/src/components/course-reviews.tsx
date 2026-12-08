'use client';

import { useEffect, useState } from 'react';

import type { PublicCourseReview } from '@/lib/api';

type Props = {
  courseUuid: string;
  initialReviews: PublicCourseReview[];
  initialAverageRating: number | null;
  initialReviewCount: number;
};

type OwnReview = {
  uuid: string;
  course_uuid: string;
  rating: number;
  comment: string | null;
};

async function responseData<T>(response: Response): Promise<T | null> {
  try {
    const body = await response.json();
    return (body?.data ?? body) as T;
  } catch {
    return null;
  }
}

export function CourseReviews({
  courseUuid,
  initialReviews,
  initialAverageRating,
  initialReviewCount,
}: Props) {
  const [reviews, setReviews] = useState(initialReviews);
  const [reviewCount, setReviewCount] = useState(initialReviewCount);
  const [average, setAverage] = useState(initialAverageRating);
  const [ownReview, setOwnReview] = useState<OwnReview | null>(null);
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState('');
  const [canReview, setCanReview] = useState(false);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let active = true;

    async function loadOwnReview() {
      try {
        const response = await fetch(
          `/api/course-reviews/${encodeURIComponent(courseUuid)}/me`,
          { cache: 'no-store' },
        );

        if (!active) return;

        if (response.status === 401) {
          setMessage('Sign in and enrol in this course to write a review.');
          return;
        }

        if (response.status === 403) {
          const errorBody = await responseData<{ detail?: string }>(response);
          const reason = errorBody?.detail ?? 'ELIGIBILITY_CHECK_FAILED';
          setMessage(`Review access denied: ${reason}`);
          return;
        }

        if (!response.ok) {
          setMessage('Unable to check your review right now.');
          return;
        }

        const data = await responseData<OwnReview | null>(response);

        if (!active) return;

        setCanReview(true);
        setOwnReview(data);

        if (data) {
          setRating(data.rating);
          setComment(data.comment ?? '');
        }
      } catch {
        if (active) setMessage('Unable to connect to the review service.');
      } finally {
        if (active) setLoading(false);
      }
    }

    void loadOwnReview();

    return () => {
      active = false;
    };
  }, [courseUuid]);

  async function submitReview(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setMessage('');

    try {
      const response = await fetch(
        `/api/course-reviews/${encodeURIComponent(courseUuid)}/me`,
        {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            rating,
            comment: comment.trim() || null,
          }),
        },
      );

      const data = await responseData<OwnReview | { detail?: string }>(response);

      if (!response.ok) {
        const detail =
          data && 'detail' in data ? data.detail : undefined;
        setMessage(detail ?? 'Could not save your review. Please try again.');
        return;
      }

      const savedReview = data as OwnReview;
      const previousReview = ownReview;

      setOwnReview(savedReview);
      setReviews(current => [
        savedReview,
        ...current.filter(review => review.uuid !== savedReview.uuid),
      ].slice(0, 50));

      if (previousReview) {
        if (reviewCount > 0 && average !== null) {
          setAverage(
            average + (savedReview.rating - previousReview.rating) / reviewCount,
          );
        }
      } else {
        setAverage(current =>
          current === null || reviewCount === 0
            ? savedReview.rating
            : (current * reviewCount + savedReview.rating) / (reviewCount + 1),
        );
        setReviewCount(current => current + 1);
      }

      setMessage('Your review has been saved.');
    } catch {
      setMessage('Unable to connect to the review service.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="mt-10" aria-labelledby="course-reviews-heading">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2
            id="course-reviews-heading"
            className="text-xl font-semibold"
          >
            Student Reviews
          </h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Feedback from students enrolled in this course.
          </p>
        </div>

        <div className="text-sm">
          {average !== null ? (
            <span className="font-semibold">
              {'★'} {average.toFixed(1)} / 5
            </span>
          ) : (
            <span className="text-muted-foreground">No ratings yet</span>
          )}
          <span className="ml-2 text-muted-foreground">
            ({reviewCount} {reviewCount === 1 ? 'review' : 'reviews'})
          </span>
        </div>
      </div>

      {reviews.length > 0 ? (
        <ul className="mt-5 space-y-3">
          {reviews.map(review => (
            <li
              key={review.uuid}
              className="rounded-[--radius-DEFAULT] border border-border bg-card p-4"
            >
              <p
                className="text-primary"
                aria-label={`${review.rating} out of 5 stars`}
              >
                {'★'.repeat(review.rating)}
                <span className="text-muted-foreground">
                  {'☆'.repeat(5 - review.rating)}
                </span>
              </p>
              {review.comment && (
                <p className="mt-2 whitespace-pre-wrap text-sm leading-6">
                  {review.comment}
                </p>
              )}
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-4 rounded-[--radius-DEFAULT] border border-border p-4 text-sm text-muted-foreground">
          No student reviews yet. Be the first to share your experience.
        </p>
      )}

      <div className="mt-6 rounded-[--radius-DEFAULT] border border-border bg-card p-5">
        <h3 className="font-semibold">
          {ownReview ? 'Edit your review' : 'Write a review'}
        </h3>

        {loading ? (
          <p className="mt-3 text-sm text-muted-foreground">
            Checking review eligibility...
          </p>
        ) : canReview ? (
          <form onSubmit={submitReview} className="mt-4 space-y-4">
            <fieldset>
              <legend className="text-sm font-medium">
                Your rating
              </legend>
              <div className="mt-2 flex gap-2">
                {[1, 2, 3, 4, 5].map(value => (
                  <button
                    key={value}
                    type="button"
                    onClick={() => setRating(value)}
                    aria-label={`Rate ${value} out of 5`}
                    aria-pressed={rating === value}
                    className={`text-2xl ${
                      value <= rating
                        ? 'text-primary'
                        : 'text-muted-foreground'
                    }`}
                  >
                    {'★'}
                  </button>
                ))}
              </div>
            </fieldset>

            <label className="block text-sm font-medium">
              Comment (optional)
              <textarea
                value={comment}
                onChange={event => setComment(event.target.value)}
                maxLength={2000}
                rows={4}
                placeholder="Share your learning experience..."
                className="mt-2 w-full rounded-[--radius-DEFAULT] border border-border bg-background p-3 text-sm"
              />
            </label>

            <button
              type="submit"
              disabled={submitting}
              className="mtns-cta rounded-[--radius-DEFAULT] px-5 py-2.5 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-60"
            >
              {submitting
                ? 'Saving...'
                : ownReview
                  ? 'Update review'
                  : 'Submit review'}
            </button>
          </form>
        ) : (
          <p className="mt-3 text-sm text-muted-foreground">
            {message}
          </p>
        )}

        {canReview && message && (
          <p className="mt-3 text-sm text-muted-foreground" role="status">
            {message}
          </p>
        )}
      </div>
    </section>
  );
}




