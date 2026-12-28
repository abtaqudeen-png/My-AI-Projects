import {
  availabilityLabels,
  maintenanceTypes,
  workDayLabels,
} from '../lib/labels';
import type { Availability, TechnicianProfileInput } from '../lib/types';

export const emptyTechnicianProfile: TechnicianProfileInput = {
  specialties: [],
  zones: [],
  work_days: [],
  work_start: null,
  work_end: null,
  availability: 'available',
  max_open_tickets: null,
};

export function TechnicianProfileForm({
  value,
  onChange,
  disabled,
}: {
  value: TechnicianProfileInput;
  onChange: (next: TechnicianProfileInput) => void;
  disabled?: boolean;
}) {
  const toggleList = (
    field: 'specialties' | 'work_days',
    item: string | number,
  ) => {
    const current = value[field] as (string | number)[];
    const next = current.includes(item)
      ? current.filter((entry) => entry !== item)
      : [...current, item];
    onChange({ ...value, [field]: next });
  };

  return (
    <fieldset className="role-fieldset">
      <legend>ملف الفني: التخصص والمنطقة والجدول</legend>
      <p className="field-hint">
        ترك التخصصات فارغة يعني فنيًا عامًا مؤهلًا لكل الأنواع، وترك
        المناطق فارغة يعني تغطية كل المباني، وترك الأيام والساعات فارغة
        يعني بلا قيد دوام.
      </p>
      <span className="field-label">التخصصات</span>
      <div className="chip-checks">
        {maintenanceTypes.map((type) => (
          <label key={type} className="chip-check">
            <input
              type="checkbox"
              checked={value.specialties.includes(type)}
              disabled={disabled}
              onChange={() => toggleList('specialties', type)}
            />
            {type}
          </label>
        ))}
      </div>
      <label className="field">
        <span>المناطق / المباني التي يغطيها (افصل بفاصلة)</span>
        <input
          type="text"
          value={value.zones.join('، ')}
          placeholder="مثال: 1، 2، الحي الشمالي"
          disabled={disabled}
          onChange={(event) =>
            onChange({
              ...value,
              zones: event.target.value
                .split(/[،,]/)
                .map((zone) => zone.trim())
                .filter(Boolean),
            })
          }
        />
      </label>
      <span className="field-label">أيام العمل</span>
      <div className="chip-checks">
        {workDayLabels.map((label, day) => (
          <label key={label} className="chip-check">
            <input
              type="checkbox"
              checked={value.work_days.includes(day)}
              disabled={disabled}
              onChange={() => toggleList('work_days', day)}
            />
            {label}
          </label>
        ))}
      </div>
      <div className="form-grid">
        <label className="field">
          <span>بداية الدوام</span>
          <input
            type="time"
            value={value.work_start ?? ''}
            disabled={disabled}
            onChange={(event) =>
              onChange({
                ...value,
                work_start: event.target.value || null,
              })
            }
          />
        </label>
        <label className="field">
          <span>نهاية الدوام</span>
          <input
            type="time"
            value={value.work_end ?? ''}
            disabled={disabled}
            onChange={(event) =>
              onChange({ ...value, work_end: event.target.value || null })
            }
          />
        </label>
        <label className="field">
          <span>حالة التوفر</span>
          <select
            value={value.availability}
            disabled={disabled}
            onChange={(event) =>
              onChange({
                ...value,
                availability: event.target.value as Availability,
              })
            }
          >
            {(Object.keys(availabilityLabels) as Availability[]).map(
              (key) => (
                <option key={key} value={key}>
                  {availabilityLabels[key]}
                </option>
              ),
            )}
          </select>
        </label>
        <label className="field">
          <span>الحد الأقصى للبلاغات المفتوحة (اختياري)</span>
          <input
            type="number"
            min={1}
            max={200}
            value={value.max_open_tickets ?? ''}
            placeholder="بلا حد"
            disabled={disabled}
            onChange={(event) =>
              onChange({
                ...value,
                max_open_tickets: event.target.value
                  ? Number(event.target.value)
                  : null,
              })
            }
          />
        </label>
      </div>
      <p className="field-hint">
        الساعات بتوقيت الرياض. نهاية قبل البداية تعني دوامًا ليليًا
        يتجاوز منتصف الليل.
      </p>
    </fieldset>
  );
}
