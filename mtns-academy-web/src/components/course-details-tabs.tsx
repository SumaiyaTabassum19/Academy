'use client';

import { useState, type FormEvent } from 'react';
import { CourseReviews } from '@/components/course-reviews';
import type { CourseDetail, PublicCourseReview } from '@/lib/api';

type Props = {
  courseUuid: string;
  courseName: string;
  courseDescription: string | null;
  curriculum: CourseDetail['curriculum'];
  lessonCount: number;
  initialReviews: PublicCourseReview[];
  initialAverageRating: number | null;
  initialReviewCount: number;
};

type Tab = 'description' | 'reviews' | 'questions';

export function CourseDetailsTabs(props: Props) {
  const {
    courseUuid,
    courseName,
    courseDescription,
    curriculum,
    lessonCount,
    initialReviews,
    initialAverageRating,
    initialReviewCount,
  } = props;

  const [activeTab, setActiveTab] = useState<Tab>('description');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{
    type: 'success' | 'error';
    text: string;
  } | null>(null);

  async function submitQuestion(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setFeedback(null);

    try {
      const response = await fetch('/api/course-questions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          course_uuid: courseUuid,
          name: name.trim(),
          email: email.trim(),
          message: message.trim(),
        }),
      });

      const result = await response.json().catch(() => null);

      if (!response.ok) {
        throw new Error(
          typeof result?.detail === 'string'
            ? result.detail
            : 'Unable to send your question. Please try again.',
        );
      }

      setFeedback({
        type: 'success',
        text: 'Your question has been sent successfully. Our team will get back to you.',
      });
      setName('');
      setEmail('');
      setMessage('');
    } catch (error) {
      setFeedback({
        type: 'error',
        text: error instanceof Error ? error.message : 'Something went wrong.',
      });
    } finally {
      setSubmitting(false);
    }
  }

  const tabs: { id: Tab; label: string }[] = [
    { id: 'description', label: 'Description' },
    { id: 'reviews', label: 'Reviews' },
    { id: 'questions', label: 'Questions About This Course' },
  ];

  return (
    <section className="mt-10">
      <div
        role="tablist"
        aria-label="Course information"
        className="flex flex-wrap gap-2 border-b border-border"
      >
        {tabs.map(tab => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={activeTab === tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={
              'border-b-2 px-4 py-3 text-sm font-medium transition-colors ' +
              (activeTab === tab.id
                ? 'border-primary text-primary'
                : 'border-transparent text-muted-foreground hover:text-foreground')
            }
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="pt-6">
        {activeTab === 'description' && (
          <div role="tabpanel">
            <h2 className="text-xl font-semibold">Course Description</h2>
            {courseDescription ? (
              <p className="mt-3 whitespace-pre-line leading-7 text-muted-foreground">
                {courseDescription}
              </p>
            ) : (
              <p className="mt-3 text-muted-foreground">
                Course description will be available soon.
              </p>
            )}

            <div className="mt-8">
              <h2 className="text-xl font-semibold">
                What you will cover
                {lessonCount > 0 && (
                  <span className="ml-2 text-base font-normal text-muted-foreground">
                    {lessonCount} lesson{lessonCount === 1 ? '' : 's'}
                  </span>
                )}
              </h2>

              {curriculum.length === 0 ? (
                <p className="mt-3 text-muted-foreground">
                  The syllabus for this course is being finalised.
                </p>
              ) : (
                <ol className="mt-4 space-y-3">
                  {curriculum.map((module, index) => (
                    <li
                      key={module.id}
                      className="rounded-[--radius-DEFAULT] border border-border bg-card p-4"
                    >
                      <h3 className="font-medium">
                        <span className="text-muted-foreground">
                          {index + 1}.
                        </span>{' '}
                        {module.title}
                      </h3>
                      {(module.lessons?.length ?? 0) > 0 && (
                        <ul className="mt-2 space-y-1 text-sm text-muted-foreground">
                          {module.lessons?.map(lesson => (
                            <li key={lesson.id}>{lesson.title}</li>
                          ))}
                        </ul>
                      )}
                    </li>
                  ))}
                </ol>
              )}
            </div>
          </div>
        )}

        {activeTab === 'reviews' && (
          <div role="tabpanel">
            <CourseReviews
              key={courseUuid}
              courseUuid={courseUuid}
              initialReviews={initialReviews}
              initialAverageRating={initialAverageRating}
              initialReviewCount={initialReviewCount}
            />
          </div>
        )}

        {activeTab === 'questions' && (
          <div role="tabpanel" className="max-w-2xl">
            <h2 className="text-xl font-semibold">Ask question?</h2>
            <p className="mt-2 text-sm text-muted-foreground">
              Have a question about {courseName}? Send us a message and our
              team will get back to you.
            </p>

            <form onSubmit={submitQuestion} className="mt-6 space-y-5">
              <div>
                <label htmlFor="course-question-name" className="mb-2 block text-sm font-medium">
                  Name
                </label>
                <input
                  id="course-question-name"
                  type="text"
                  autoComplete="name"
                  required
                  minLength={2}
                  maxLength={200}
                  value={name}
                  onChange={event => setName(event.target.value)}
                  className="w-full rounded-[--radius-DEFAULT] border border-border bg-background px-4 py-3 text-sm outline-none focus:border-primary"
                  placeholder="Enter your name"
                />
              </div>

              <div>
                <label htmlFor="course-question-email" className="mb-2 block text-sm font-medium">
                  Email
                </label>
                <input
                  id="course-question-email"
                  type="email"
                  autoComplete="email"
                  required
                  maxLength={320}
                  value={email}
                  onChange={event => setEmail(event.target.value)}
                  className="w-full rounded-[--radius-DEFAULT] border border-border bg-background px-4 py-3 text-sm outline-none focus:border-primary"
                  placeholder="Enter your email address"
                />
              </div>

              <div>
                <label htmlFor="course-question-message" className="mb-2 block text-sm font-medium">
                  Message
                </label>
                <textarea
                  id="course-question-message"
                  required
                  minLength={5}
                  maxLength={5000}
                  rows={5}
                  value={message}
                  onChange={event => setMessage(event.target.value)}
                  className="w-full resize-y rounded-[--radius-DEFAULT] border border-border bg-background px-4 py-3 text-sm outline-none focus:border-primary"
                  placeholder="Write your question here..."
                />
              </div>

              {feedback && (
                <p
                  role="status"
                  aria-live="polite"
                  className={
                    'text-sm ' +
                    (feedback.type === 'success'
                      ? 'text-primary'
                      : 'text-destructive')
                  }
                >
                  {feedback.text}
                </p>
              )}

              <button
                type="submit"
                disabled={submitting}
                className="mtns-cta inline-flex items-center justify-center rounded-[--radius-DEFAULT] px-6 py-3 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-60"
              >
                {submitting ? 'Sending...' : 'Send Message'}
              </button>
            </form>
          </div>
        )}
      </div>
    </section>
  );
}

