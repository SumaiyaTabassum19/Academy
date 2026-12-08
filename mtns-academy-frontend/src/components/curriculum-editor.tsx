import { useState } from 'react'
import {
  RiAddLine,
  RiArrowUpLine,
  RiArrowDownLine,
  RiDeleteBinLine,
  RiArrowDownSLine,
  RiArrowRightSLine,
} from '@remixicon/react'

import type { CurriculumModule, CurriculumClass, CurriculumTopic } from '@/types/api'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { LessonVideoUpload } from '@/components/lesson-video-upload'

interface Props {
  value: CurriculumModule[]
  onChange: (modules: CurriculumModule[]) => void
  courseUuid?: string
}

function reorder<T extends { order: number }>(arr: T[]): T[] {
  return arr.map((item, i) => ({ ...item, order: i }))
}

export function CurriculumEditor({ value, onChange, courseUuid }: Props) {
  const [collapsedModules, setCollapsedModules] = useState<Set<string>>(new Set())
  const [collapsedClasses, setCollapsedClasses] = useState<Set<string>>(new Set())

  function toggleModule(moduleId: string) {
    setCollapsedModules(prev => {
      const next = new Set(prev)
      if (next.has(moduleId)) next.delete(moduleId)
      else next.add(moduleId)
      return next
    })
  }

  function toggleClass(moduleId: string, classId: string) {
    const key = `${moduleId}/${classId}`
    setCollapsedClasses(prev => {
      const next = new Set(prev)
      if (next.has(key)) next.delete(key)
      else next.add(key)
      return next
    })
  }

  function addModule() {
    const newModule: CurriculumModule = {
      id: crypto.randomUUID(),
      title: '',
      order: value.length,
      classes: [],
    }
    onChange(reorder([...value, newModule]))
  }

  function removeModule(moduleId: string) {
    onChange(reorder(value.filter(m => m.id !== moduleId)))
  }

  function moveModule(moduleId: string, direction: -1 | 1) {
    const idx = value.findIndex(m => m.id === moduleId)
    if (idx < 0) return
    const next = [...value]
    const swapIdx = idx + direction
    if (swapIdx < 0 || swapIdx >= next.length) return
    ;[next[idx], next[swapIdx]] = [next[swapIdx], next[idx]]
    onChange(reorder(next))
  }

  function updateModuleTitle(moduleId: string, title: string) {
    onChange(value.map(m => (m.id === moduleId ? { ...m, title } : m)))
  }

  function addClass(moduleId: string) {
    onChange(
      value.map(m => {
        if (m.id !== moduleId) return m
        const newClass: CurriculumClass = {
          id: crypto.randomUUID(),
          title: '',
          order: m.classes.length,
          topics: [],
        }
        return { ...m, classes: reorder([...m.classes, newClass]) }
      }),
    )
  }

  function removeClass(moduleId: string, classId: string) {
    onChange(
      value.map(m => {
        if (m.id !== moduleId) return m
        return { ...m, classes: reorder(m.classes.filter(c => c.id !== classId)) }
      }),
    )
  }

  function moveClass(moduleId: string, classId: string, direction: -1 | 1) {
    onChange(
      value.map(m => {
        if (m.id !== moduleId) return m
        const idx = m.classes.findIndex(c => c.id === classId)
        if (idx < 0) return m
        const next = [...m.classes]
        const swapIdx = idx + direction
        if (swapIdx < 0 || swapIdx >= next.length) return m
        ;[next[idx], next[swapIdx]] = [next[swapIdx], next[idx]]
        return { ...m, classes: reorder(next) }
      }),
    )
  }

  function updateClassTitle(moduleId: string, classId: string, title: string) {
    onChange(
      value.map(m => {
        if (m.id !== moduleId) return m
        return {
          ...m,
          classes: m.classes.map(c => (c.id === classId ? { ...c, title } : c)),
        }
      }),
    )
  }

  function addTopic(moduleId: string, classId: string) {
    onChange(
      value.map(m => {
        if (m.id !== moduleId) return m
        return {
          ...m,
          classes: m.classes.map(c => {
            if (c.id !== classId) return c
            const newTopic: CurriculumTopic = {
              id: crypto.randomUUID(),
              title: '',
              order: c.topics.length,
            }
            return { ...c, topics: reorder([...c.topics, newTopic]) }
          }),
        }
      }),
    )
  }

  function removeTopic(moduleId: string, classId: string, topicId: string) {
    onChange(
      value.map(m => {
        if (m.id !== moduleId) return m
        return {
          ...m,
          classes: m.classes.map(c => {
            if (c.id !== classId) return c
            return { ...c, topics: reorder(c.topics.filter(t => t.id !== topicId)) }
          }),
        }
      }),
    )
  }

  function moveTopic(moduleId: string, classId: string, topicId: string, direction: -1 | 1) {
    onChange(
      value.map(m => {
        if (m.id !== moduleId) return m
        return {
          ...m,
          classes: m.classes.map(c => {
            if (c.id !== classId) return c
            const idx = c.topics.findIndex(t => t.id === topicId)
            if (idx < 0) return c
            const next = [...c.topics]
            const swapIdx = idx + direction
            if (swapIdx < 0 || swapIdx >= next.length) return c
            ;[next[idx], next[swapIdx]] = [next[swapIdx], next[idx]]
            return { ...c, topics: reorder(next) }
          }),
        }
      }),
    )
  }

  function updateTopicTitle(moduleId: string, classId: string, topicId: string, title: string) {
    onChange(
      value.map(m => {
        if (m.id !== moduleId) return m
        return {
          ...m,
          classes: m.classes.map(c => {
            if (c.id !== classId) return c
            return {
              ...c,
              topics: c.topics.map(t => (t.id === topicId ? { ...t, title } : t)),
            }
          }),
        }
      }),
    )
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium text-foreground">Curriculum</span>
        <Button type="button" variant="outline" size="sm" onClick={addModule} className="h-7 gap-1 text-xs">
          <RiAddLine className="h-3.5 w-3.5" />
          Add module
        </Button>
      </div>

      {value.length === 0 ? (
        <div className="rounded-md border border-dashed border-border p-8 text-center">
          <p className="text-sm text-muted-foreground mb-3">No modules yet. Build your curriculum by adding modules.</p>
          <Button type="button" variant="outline" size="sm" onClick={addModule} className="gap-1.5">
            <RiAddLine className="h-3.5 w-3.5" />
            Add your first module
          </Button>
        </div>
      ) : (
        <div className="space-y-2">
          {value.map((mod, modIdx) => {
            const isModCollapsed = collapsedModules.has(mod.id)
            return (
              <div key={mod.id} className="rounded-md border border-border bg-card">
                <div className="flex items-center gap-1.5 px-3 py-2">
                  <button
                    type="button"
                    onClick={() => toggleModule(mod.id)}
                    className="shrink-0 text-muted-foreground hover:text-foreground transition-colors"
                  >
                    {isModCollapsed ? (
                      <RiArrowRightSLine className="h-4 w-4" />
                    ) : (
                      <RiArrowDownSLine className="h-4 w-4" />
                    )}
                  </button>
                  <Input
                    value={mod.title}
                    onChange={e => updateModuleTitle(mod.id, e.target.value)}
                    placeholder={`Module ${modIdx + 1} title`}
                    className="h-8 flex-1 text-sm font-medium"
                  />
                  <div className="flex items-center gap-0.5 shrink-0">
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      className="h-7 w-7"
                      disabled={modIdx === 0}
                      onClick={() => moveModule(mod.id, -1)}
                    >
                      <RiArrowUpLine className="h-3.5 w-3.5" />
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      className="h-7 w-7"
                      disabled={modIdx === value.length - 1}
                      onClick={() => moveModule(mod.id, 1)}
                    >
                      <RiArrowDownLine className="h-3.5 w-3.5" />
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      className="h-7 w-7 text-destructive hover:text-destructive"
                      onClick={() => removeModule(mod.id)}
                    >
                      <RiDeleteBinLine className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </div>

                {!isModCollapsed && (
                  <div className="border-t border-border px-3 pb-3 pt-2 space-y-2">
                    {mod.classes.map((cls, clsIdx) => {
                      const isClsCollapsed = collapsedClasses.has(`${mod.id}/${cls.id}`)
                      return (
                        <div
                          key={cls.id}
                          className={cn(
                            'rounded border border-border/60 bg-muted/30 ml-4',
                          )}
                        >
                          <div className="flex items-center gap-1.5 px-2.5 py-1.5">
                            <button
                              type="button"
                              onClick={() => toggleClass(mod.id, cls.id)}
                              className="shrink-0 text-muted-foreground hover:text-foreground transition-colors"
                            >
                              {isClsCollapsed ? (
                                <RiArrowRightSLine className="h-3.5 w-3.5" />
                              ) : (
                                <RiArrowDownSLine className="h-3.5 w-3.5" />
                              )}
                            </button>
                            <Input
                              value={cls.title}
                              onChange={e => updateClassTitle(mod.id, cls.id, e.target.value)}
                              placeholder={`Class ${clsIdx + 1} title`}
                              className="h-7 flex-1 text-sm"
                            />
                            <div className="flex items-center gap-0.5 shrink-0">
                              <Button
                                type="button"
                                variant="ghost"
                                size="icon"
                                className="h-6 w-6"
                                disabled={clsIdx === 0}
                                onClick={() => moveClass(mod.id, cls.id, -1)}
                              >
                                <RiArrowUpLine className="h-3 w-3" />
                              </Button>
                              <Button
                                type="button"
                                variant="ghost"
                                size="icon"
                                className="h-6 w-6"
                                disabled={clsIdx === mod.classes.length - 1}
                                onClick={() => moveClass(mod.id, cls.id, 1)}
                              >
                                <RiArrowDownLine className="h-3 w-3" />
                              </Button>
                              <Button
                                type="button"
                                variant="ghost"
                                size="icon"
                                className="h-6 w-6 text-destructive hover:text-destructive"
                                onClick={() => removeClass(mod.id, cls.id)}
                              >
                                <RiDeleteBinLine className="h-3 w-3" />
                              </Button>
                            </div>
                          </div>

                          {!isClsCollapsed && (
                            <div className="border-t border-border/60 px-2.5 pb-2 pt-1.5 space-y-1 ml-4">
                              {courseUuid && (
                                <LessonVideoUpload
                                  courseUuid={courseUuid}
                                  lessonKey={cls.id}
                                />
                              )}
                              {cls.topics.map((topic, topicIdx) => (
                                <div key={topic.id} className="flex items-center gap-1.5">
                                  <span className="text-muted-foreground text-xs shrink-0">â€¢</span>
                                  <Input
                                    value={topic.title}
                                    onChange={e =>
                                      updateTopicTitle(mod.id, cls.id, topic.id, e.target.value)
                                    }
                                    placeholder={`Topic ${topicIdx + 1}`}
                                    className="h-7 flex-1 text-sm"
                                  />
                                  <div className="flex items-center gap-0.5 shrink-0">
                                    <Button
                                      type="button"
                                      variant="ghost"
                                      size="icon"
                                      className="h-6 w-6"
                                      disabled={topicIdx === 0}
                                      onClick={() => moveTopic(mod.id, cls.id, topic.id, -1)}
                                    >
                                      <RiArrowUpLine className="h-3 w-3" />
                                    </Button>
                                    <Button
                                      type="button"
                                      variant="ghost"
                                      size="icon"
                                      className="h-6 w-6"
                                      disabled={topicIdx === cls.topics.length - 1}
                                      onClick={() => moveTopic(mod.id, cls.id, topic.id, 1)}
                                    >
                                      <RiArrowDownLine className="h-3 w-3" />
                                    </Button>
                                    <Button
                                      type="button"
                                      variant="ghost"
                                      size="icon"
                                      className="h-6 w-6 text-destructive hover:text-destructive"
                                      onClick={() => removeTopic(mod.id, cls.id, topic.id)}
                                    >
                                      <RiDeleteBinLine className="h-3 w-3" />
                                    </Button>
                                  </div>
                                </div>
                              ))}
                              <Button
                                type="button"
                                variant="ghost"
                                size="sm"
                                className="h-7 gap-1 text-xs mt-1"
                                onClick={() => addTopic(mod.id, cls.id)}
                              >
                                <RiAddLine className="h-3 w-3" />
                                Add topic
                              </Button>
                            </div>
                          )}
                        </div>
                      )
                    })}

                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      className="h-7 gap-1 text-xs ml-4"
                      onClick={() => addClass(mod.id)}
                    >
                      <RiAddLine className="h-3 w-3" />
                      Add class
                    </Button>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}


