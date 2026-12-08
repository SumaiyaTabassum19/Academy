import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { LearningPlayer } from "@/components/learning-player";
import { Container } from "@/components/ui";
import { getCourse } from "@/lib/api";

type Props = {
  params: Promise<{ slug: string }>;
};

export const dynamic = "force-dynamic";

export async function generateMetadata({
  params,
}: Props): Promise<Metadata> {
  const { slug } = await params;
  const course = await getCourse(slug);

  if (!course) {
    return {
      title: "Course not found",
      robots: { index: false, follow: false },
    };
  }

  return {
    title: `${course.name} | Learning Portal`,
    description: `Continue learning ${course.name} at MTNS Academy.`,
    robots: { index: false, follow: false },
  };
}

export default async function NCoursePage({ params }: Props) {
  const { slug } = await params;
  const course = await getCourse(slug);

  if (!course) notFound();

  return (
    <main className="min-h-screen bg-background py-6 sm:py-9">
      <Container>
        <LearningPlayer course={course} />
      </Container>
    </main>
  );
}