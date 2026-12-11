const MINUTES_PER_HOUR = 60;
const FRACTION_TOLERANCE = 0.02;

const FRACTIONS: [number, string][] = [
	[0.125, '⅛'],
	[0.25, '¼'],
	[0.333, '⅓'],
	[0.5, '½'],
	[0.667, '⅔'],
	[0.75, '¾']
];

/** "45m", "1h", "1h 30m"; an em dash when unknown. */
export const formatDuration = (minutes: number | null | undefined): string => {
	if (minutes === null || minutes === undefined) {
		return '—';
	}

	if (minutes < MINUTES_PER_HOUR) {
		return `${minutes}m`;
	}

	const hours = minutes / MINUTES_PER_HOUR;
	const rest = minutes % MINUTES_PER_HOUR;

	return rest ? `${hours}h ${rest}m` : `${hours}h`;
};

/** Cook-friendly quantities: 0.5 -> "½", 1.5 -> "1½", 2 -> "2", 0.4 -> "0.4". */
export const formatQuantity = (quantity: number | null | undefined): string => {
	if (quantity === null || quantity === undefined) {
		return '';
	}

	const whole = Math.round(quantity);
	const fraction = quantity - Math.floor(quantity);

	if (fraction < FRACTION_TOLERANCE) {
		return String(whole);
	}

	const match = FRACTIONS.find(([value]) => Math.abs(value - fraction) < FRACTION_TOLERANCE);

	if (!match) {
		return String(Number(quantity.toFixed(2)));
	}

	return whole > 0 ? `${whole}${match[1]}` : match[1];
};

/** "2 cup flour, sifted" from an ingredient's parts. */
export const formatIngredient = (ingredient: {
	quantity: number | null;
	unit: string | null;
	name: string;
	note: string | null;
}): string => {
	const amount = [formatQuantity(ingredient.quantity), ingredient.unit].filter(Boolean).join(' ');
	const text = [amount, ingredient.name].filter(Boolean).join(' ');

	return ingredient.note ? `${text}, ${ingredient.note}` : text;
};
