// import { createFileRoute, Link } from '@tanstack/react-router'
//import { createFileRoute, Link, Outlet } from '@tanstack/react-router'
import { createFileRoute, Link } from '@tanstack/react-router'
import { useQuery } from '@tanstack/react-query'
import {
  RiArrowLeftLine,
  RiEditLine,
  RiTimeLine,
  RiVideoLine,
  RiArrowDownSLine,
  RiArrowRightSLine,
  RiBookLine,
  RiLayoutGridLine,
  RiListCheck2,
} from '@remixicon/react'
import { useState } from 'react'

// import { courseQueryOptions } from '@/lib/queries'
import {
  courseQueryOptions,
  currentUserRolesQueryOptions,
} from '@/lib/queries'

import { CourseAssignmentManager } from '@/components/course-assignment-manager'
import type { CurriculumModule } from '@/types/api'
import { CoursePriceCard } from '@/components/course-price-card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'

export const Route = createFileRoute('/_authenticated/courses/$uuid')({
  loader: ({ context, params }) =>
    context.queryClient.ensureQueryData(courseQueryOptions(params.uuid)),
  component: CourseDetailPage,
})

const statusConfig = {
  draft: { label: 'Draft', variant: 'secondary' as const },
  published: { label: 'Published', variant: 'default' as const },
  archived: { label: 'Archived', variant: 'outline' as const },
}

function CurriculumOutline({ modules }: { modules: CurriculumModule[] }) {
  const [collapsed, setCollapsed] = useState<Set<string>>(new Set())

  function toggle(id: string) {
    setCollapsed(prev => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  if (modules.length === 0) return null

  return (
    <div className="divide-y divide-border">
      {modules.map((mod, modIdx) => {
        const isCollapsed = collapsed.has(mod.id)
        const classCount = mod.classes.length
        const topicCount = mod.classes.reduce((s, c) => s + c.topics.length, 0)

        return (
          <div key={mod.id}>
            <button
              type="button"
              onClick={() => toggle(mod.id)}
              className="flex w-full items-center gap-4 px-6 py-4 text-left hover:bg-muted/40 transition-colors"
            >
              <span className="shrink-0 w-9 text-sm font-mono text-muted-foreground tabular-nums">
                {String(modIdx + 1).padStart(2, '0')}
              </span>
              <span className="flex-1 text-base font-semibold text-foreground">
                {mod.title || `Module ${modIdx + 1}`}
              </span>
              <span className="text-sm text-muted-foreground shrink-0 hidden sm:block">
                {classCount} {classCount === 1 ? 'class' : 'classes'}
                {topicCount > 0 && ` · ${topicCount} topics`}
              </span>
              {isCollapsed ? (
                <RiArrowRightSLine className="h-5 w-5 shrink-0 text-muted-foreground" />
              ) : (
                <RiArrowDownSLine className="h-5 w-5 shrink-0 text-muted-foreground" />
              )}
            </button>

            {!isCollapsed && classCount > 0 && (
              <div className="bg-muted/20 divide-y divide-border/60">
                {mod.classes.map((cls, clsIdx) => (
                  <div key={cls.id}>
                    <div className="flex items-start gap-4 px-6 py-3.5 pl-20">
                      <span className="shrink-0 w-9 text-sm font-mono text-muted-foreground tabular-nums mt-0.5">
                        {modIdx + 1}.{clsIdx + 1}
                      </span>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-foreground">
                          {cls.title || `Class ${clsIdx + 1}`}
                        </p>
                        {cls.topics.length > 0 && (
                          <ul className="mt-2.5 space-y-1.5">
                            {cls.topics.map((topic, topicIdx) => (
                              <li
                                key={topic.id}
                                className="flex items-baseline gap-2.5 text-sm text-muted-foreground"
                              >
                                <span className="shrink-0 font-mono text-xs">
                                  {modIdx + 1}.{clsIdx + 1}.{topicIdx + 1}
                                </span>
                                <span>{topic.title || `Topic ${topicIdx + 1}`}</span>
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>
                      <span className="text-sm text-muted-foreground shrink-0 mt-0.5 hidden sm:block">
                        {cls.topics.length} {cls.topics.length === 1 ? 'topic' : 'topics'}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}

// function CourseDetailPage() {
  // const { uuid } = Route.useParams()
  // const { data: course, isLoading } = useQuery(courseQueryOptions(uuid))
function CourseDetailPage() {
  const { uuid } = Route.useParams()
  const { data: course, isLoading } = useQuery(courseQueryOptions(uuid))
  const { data: currentUserRoles } = useQuery(currentUserRolesQueryOptions)

  const isSuperadmin =
    currentUserRoles?.roles.includes('superadmin') ?? false

  if (isLoading || !course) {
    return <div className="p-6 text-muted-foreground animate-pulse">Loading…</div>
  }

  const status = statusConfig[course.status] ?? statusConfig.draft
  const modules = course.curriculum ?? []
  const totalClasses = modules.reduce((s, m) => s + m.classes.length, 0)
  const totalTopics = modules.reduce((s, m) => m.classes.reduce((t, c) => t + c.topics.length, s), 0)

  return (
    <div className="px-4 py-5 sm:px-8 sm:py-6 max-w-4xl mx-auto space-y-6">
      {/* Page header */}
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" className="h-9 w-9 shrink-0" asChild>
          <Link to="/courses">
            <RiArrowLeftLine className="h-5 w-5" />
          </Link>
        </Button>
        <h1 className="text-2xl font-semibold text-foreground flex-1 truncate">{course.name}</h1>
        <Button asChild>
          <Link to="/courses/$uuid/edit" params={{ uuid: course.uuid }}>
            <RiEditLine className="h-4 w-4 mr-1.5" />
            Edit
          </Link>
        </Button>
      </div>

      {/* Overview card */}
      <Card>
        <CardContent className="pt-6 space-y-5">
          {/* Title row */}
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold text-foreground leading-snug">{course.name}</h2>
              {course.slug && (
                <p className="text-sm text-muted-foreground font-mono mt-1">{course.slug}</p>
              )}
            </div>
            <Badge variant={status.variant} className="shrink-0 mt-1 text-sm px-3 py-1">{status.label}</Badge>
          </div>

          {/* Categories */}
          {course.category_names.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {course.category_names.map(name => (
                <Badge key={name} variant="outline" className="text-sm font-normal px-3 py-1">
                  {name}
                </Badge>
              ))}
            </div>
          )}

          {/* Description */}
          {course.description && (
            <p className="text-base text-muted-foreground leading-relaxed">{course.description}</p>
          )}

          <Separator />

          {/* Stats row */}
          <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
            {course.duration != null && (
              <div className="flex items-center gap-2 text-base text-muted-foreground">
                <RiTimeLine className="h-5 w-5 shrink-0" />
                <span>{course.duration} min</span>
              </div>
            )}
            {modules.length > 0 && (
              <>
                <div className="flex items-center gap-2 text-base text-muted-foreground">
                  <RiBookLine className="h-5 w-5 shrink-0" />
                  <span>{modules.length} {modules.length === 1 ? 'module' : 'modules'}</span>
                </div>
                <div className="flex items-center gap-2 text-base text-muted-foreground">
                  <RiLayoutGridLine className="h-5 w-5 shrink-0" />
                  <span>{totalClasses} {totalClasses === 1 ? 'class' : 'classes'}</span>
                </div>
                <div className="flex items-center gap-2 text-base text-muted-foreground">
                  <RiListCheck2 className="h-5 w-5 shrink-0" />
                  <span>{totalTopics} {totalTopics === 1 ? 'topic' : 'topics'}</span>
                </div>
              </>
            )}
            {course.demo_video_url && (
              <div className="flex items-center gap-2 text-base">
                <RiVideoLine className="h-5 w-5 shrink-0 text-muted-foreground" />
                <a
                  href={course.demo_video_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-primary hover:underline"
                >
                  Demo video
                </a>
              </div>
            )}
            {course.published_at && (
              <span className="text-sm text-muted-foreground ml-auto">
                Published {new Date(course.published_at).toLocaleDateString(undefined, { dateStyle: 'medium' })}
              </span>
            )}
          </div>
        </CardContent>
      </Card>

      {isSuperadmin && (
        <CourseAssignmentManager courseUuid={course.uuid} />
        )}
      <CoursePriceCard courseUuid={course.uuid} />

      {/* Curriculum */}
      {modules.length > 0 && (
        <Card className="overflow-hidden">
          <div className="px-6 py-4 border-b border-border bg-muted/30">
            <h3 className="text-base font-semibold text-foreground">Course Curriculum</h3>
            <p className="text-sm text-muted-foreground mt-0.5">
              {modules.length} modules · {totalClasses} classes · {totalTopics} topics
            </p>
          </div>
          <CurriculumOutline modules={modules} />
        </Card>
      )}
    </div>
  )
}

