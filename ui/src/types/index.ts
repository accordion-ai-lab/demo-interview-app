export interface Ingredient {
	id: number;
	position: number;
	quantity: number | null;
	unit: string | null;
	name: string;
	note: string | null;
}

export interface Step {
	id: number;
	position: number;
	text: string;
}

export interface RecipeImage {
	id: number;
	url: string;
	alt: string | null;
}

export interface RecipeSummary {
	id: number;
	title: string;
	description: string | null;
	imageUrl: string | null;
	tags: string[];
	favorite: boolean;
	servings: number | null;
	totalMinutes: number | null;
	createdAt: string;
}

export interface RecipeDetail extends RecipeSummary {
	sourceUrl: string | null;
	prepMinutes: number | null;
	cookMinutes: number | null;
	notes: string | null;
	updatedAt: string;
	ingredients: Ingredient[];
	steps: Step[];
	images: RecipeImage[];
}

export interface RecipeListResponse {
	items: RecipeSummary[];
	total: number;
	page: number;
	pageSize: number;
}

export interface RecipeUpdate {
	title: string;
	description: string | null;
	servings: number | null;
	prepMinutes: number | null;
	cookMinutes: number | null;
	tags: string[];
	notes: string | null;
	favorite: boolean;
}

export interface ImportJob {
	id: number;
	url: string;
	status: 'running' | 'done' | 'failed';
	extractor: string | null;
	error: string | null;
	recipeId: number | null;
	createdAt: string;
	finishedAt: string | null;
}

export interface ShoppingItem {
	name: string;
	quantity: number | null;
	unit: string | null;
	recipes: string[];
}
