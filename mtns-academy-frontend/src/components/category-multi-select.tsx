import { useState } from 'react'
import { RiAddLine, RiCheckLine, RiCloseLine, RiSearchLine, RiArrowDownSLine } from '@remixicon/react'

import type { CourseCategory } from '@/types/api'
import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'

interface Props {
  categories: CourseCategory[]
  value: number[]
  onChange: (ids: number[]) => void
  error?: boolean
  onCreateNew: () => void
}

export function CategoryMultiSelect({ categories, value, onChange, error, onCreateNew }: Props) {
  const [open, setOpen] = useState(false)
  const [search, setSearch] = useState('')

  const filtered = categories.filter(c =>
    c.name.toLowerCase().includes(search.toLowerCase()),
  )

  function toggle(id: number) {
    onChange(value.includes(id) ? value.filter(x => x !== id) : [...value, id])
  }

  function remove(id: number, e: React.MouseEvent) {
    e.stopPropagation()
    onChange(value.filter(x => x !== id))
  }

  const selectedCategories = value
    .map(id => categories.find(c => c.id === id))
    .filter(Boolean) as CourseCategory[]

  return (
    <div className="space-y-1.5">
      <Popover open={open} onOpenChange={setOpen}>
        <PopoverTrigger asChild>
          <button
            type="button"
            aria-invalid={error}
            className={cn(
              'flex min-h-9 w-full flex-wrap items-center gap-1.5 rounded-md border px-3 py-1.5 text-sm transition-colors',
              'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
              error ? 'border-destructive' : 'border-input',
              'bg-background hover:bg-muted/30',
            )}
          >
            {selectedCategories.length === 0 ? (
              <span className="text-muted-foreground flex-1 text-left">Select categories…</span>
            ) : (
              selectedCategories.map(cat => (
                <Badge key={cat.id} variant="secondary" className="gap-0.5 pr-0.5 text-xs font-normal">
                  {cat.name}
                  <span
                    role="button"
                    tabIndex={0}
                    onClick={e => remove(cat.id!, e)}
                    onKeyDown={e => e.key === 'Enter' && remove(cat.id!, e as unknown as React.MouseEvent)}
                    className="ml-0.5 rounded-sm p-0.5 hover:bg-foreground/10"
                  >
                    <RiCloseLine className="h-3 w-3" />
                  </span>
                </Badge>
              ))
            )}
            <RiArrowDownSLine className="ml-auto h-4 w-4 shrink-0 text-muted-foreground" />
          </button>
        </PopoverTrigger>

        <PopoverContent className="w-[--radix-popover-trigger-width] p-0" align="start">
          <div className="flex items-center border-b border-border px-3">
            <RiSearchLine className="h-4 w-4 shrink-0 text-muted-foreground" />
            <Input
              value={search}
              onChange={e => setSearch(e.target.value)}
              placeholder="Search categories…"
              className="h-9 border-0 bg-transparent shadow-none focus-visible:ring-0 px-2"
            />
          </div>

          <div className="max-h-52 overflow-y-auto">
            {filtered.length === 0 ? (
              <p className="px-3 py-4 text-center text-sm text-muted-foreground">
                {search ? 'No categories match.' : 'No categories yet.'}
              </p>
            ) : (
              filtered.map(cat => {
                const checked = value.includes(cat.id!)
                return (
                  <button
                    key={cat.uuid}
                    type="button"
                    onClick={() => toggle(cat.id!)}
                    className="flex w-full items-center gap-2 px-3 py-2 text-sm hover:bg-muted/50 transition-colors"
                  >
                    <div
                      className={cn(
                        'flex h-4 w-4 shrink-0 items-center justify-center rounded border',
                        checked ? 'border-primary bg-primary text-primary-foreground' : 'border-input',
                      )}
                    >
                      {checked && <RiCheckLine className="h-3 w-3" />}
                    </div>
                    <span className="flex-1 text-left">{cat.name}</span>
                  </button>
                )
              })
            )}
          </div>

          <div className="border-t border-border p-1">
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="w-full justify-start gap-2 text-xs"
              onClick={() => {
                setOpen(false)
                onCreateNew()
              }}
            >
              <RiAddLine className="h-3.5 w-3.5" />
              Create new category
            </Button>
          </div>
        </PopoverContent>
      </Popover>
    </div>
  )
}
