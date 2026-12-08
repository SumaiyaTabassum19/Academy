import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';

import { getApiErrorMessage } from '@/lib/api';
import { coursePriceQueryOptions, useSetCoursePriceMutation } from '@/lib/queries';
import type { SetCoursePriceRequest } from '@/types/api';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Separator } from '@/components/ui/separator';

interface Props {
  courseUuid: string;
}

const EMPTY: SetCoursePriceRequest = {
  actual_price: '',
  discount_price: '',
  vat_percent: '0',
  tax_percent: '0',
  service_charge: '0',
};

/** Amounts arrive as decimal strings and are displayed as-is. Parsing them into
 *  a JS number would reintroduce exactly the float error the backend avoids. */
function money(amount: string, currency: string) {
  return `${amount} ${currency}`;
}

export function CoursePriceCard({ courseUuid }: Props) {
  const { data: price, isLoading } = useQuery(coursePriceQueryOptions(courseUuid));
  const setPrice = useSetCoursePriceMutation(courseUuid);

  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState<SetCoursePriceRequest>(EMPTY);
  const [error, setError] = useState('');

  function startEditing() {
    setForm(
      price
        ? {
            actual_price: price.actual_price,
            discount_price: price.discount_price ?? '',
            vat_percent: price.vat_percent,
            tax_percent: price.tax_percent,
            service_charge: price.service_charge,
          }
        : EMPTY,
    );
    setError('');
    setEditing(true);
  }

  async function save() {
    if (!form.actual_price.trim()) return setError('A list price is required.');
    setError('');
    try {
      await setPrice.mutateAsync({
        ...form,
        // An empty discount field means "no discount", not "zero".
        discount_price: form.discount_price?.trim() ? form.discount_price : null,
      });
      toast.success('Price published. The previous price is kept in history.');
      setEditing(false);
    } catch (e) {
      setError(getApiErrorMessage(e));
    }
  }

  if (isLoading) {
    return <div className="text-sm text-muted-foreground animate-pulse">Loading price…</div>;
  }

  return (
    <Card>
      <CardHeader className="flex-row items-start justify-between gap-4 space-y-0">
        <div>
          <CardTitle className="text-base">Pricing</CardTitle>
          <CardDescription>
            Publishing a price supersedes the current one. Existing enrolments keep what they were charged.
          </CardDescription>
        </div>
        {!editing && (
          <Button variant="outline" size="sm" onClick={startEditing}>
            {price ? 'Change price' : 'Set a price'}
          </Button>
        )}
      </CardHeader>

      <CardContent className="space-y-4">
        {error && <p className="text-sm text-destructive">{error}</p>}

        {!editing && !price && (
          <p className="text-sm text-muted-foreground">
            No price set — this course enrols as free.
          </p>
        )}

        {!editing && price && (
          <div className="space-y-3">
            <div className="flex items-baseline gap-3">
              <span className="text-2xl font-semibold">
                {money(price.breakdown.total_amount, price.currency)}
              </span>
              {price.discount_price && <Badge variant="secondary">Discounted</Badge>}
            </div>

            <Separator />

            <dl className="grid grid-cols-2 gap-y-1.5 text-sm">
              <dt className="text-muted-foreground">List price</dt>
              <dd className="text-right">{money(price.actual_price, price.currency)}</dd>

              {price.discount_price && (
                <>
                  <dt className="text-muted-foreground">Discount</dt>
                  <dd className="text-right">−{money(price.breakdown.discount_amount, price.currency)}</dd>
                </>
              )}

              <dt className="text-muted-foreground">VAT ({price.vat_percent}%)</dt>
              <dd className="text-right">{money(price.breakdown.vat_amount, price.currency)}</dd>

              <dt className="text-muted-foreground">Tax ({price.tax_percent}%)</dt>
              <dd className="text-right">{money(price.breakdown.tax_amount, price.currency)}</dd>

              <dt className="text-muted-foreground">Service charge</dt>
              <dd className="text-right">
                {money(price.breakdown.service_charge_amount, price.currency)}
              </dd>

              <dt className="font-medium pt-1.5">Learner pays</dt>
              <dd className="text-right font-medium pt-1.5">
                {money(price.breakdown.total_amount, price.currency)}
              </dd>
            </dl>
          </div>
        )}

        {editing && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label htmlFor="actual_price">List price</Label>
                <Input
                  id="actual_price"
                  inputMode="decimal"
                  placeholder="5000.00"
                  value={form.actual_price}
                  onChange={e => setForm({ ...form, actual_price: e.target.value })}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="discount_price">Discounted price</Label>
                <Input
                  id="discount_price"
                  inputMode="decimal"
                  placeholder="optional"
                  value={form.discount_price ?? ''}
                  onChange={e => setForm({ ...form, discount_price: e.target.value })}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="vat_percent">VAT %</Label>
                <Input
                  id="vat_percent"
                  inputMode="decimal"
                  value={form.vat_percent ?? '0'}
                  onChange={e => setForm({ ...form, vat_percent: e.target.value })}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="tax_percent">Tax %</Label>
                <Input
                  id="tax_percent"
                  inputMode="decimal"
                  value={form.tax_percent ?? '0'}
                  onChange={e => setForm({ ...form, tax_percent: e.target.value })}
                />
              </div>
              <div className="space-y-1.5 col-span-2">
                <Label htmlFor="service_charge">Service charge</Label>
                <Input
                  id="service_charge"
                  inputMode="decimal"
                  value={form.service_charge ?? '0'}
                  onChange={e => setForm({ ...form, service_charge: e.target.value })}
                />
              </div>
            </div>

            <p className="text-xs text-muted-foreground">
              VAT and tax are charged on the discounted price, not on each other or on the service charge.
            </p>

            <div className="flex gap-2">
              <Button onClick={save} disabled={setPrice.isPending}>
                {setPrice.isPending ? 'Publishing…' : 'Publish price'}
              </Button>
              <Button variant="outline" onClick={() => setEditing(false)}>
                Cancel
              </Button>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
