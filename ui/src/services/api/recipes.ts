import { apiClient } from '@/config/api';
import type { ImportJob, RecipeDetail, RecipeListResponse, RecipeUpdate, ShoppingItem } from '@/types';

export interface RecipeListParams {
	search?: string;
	tag?: string;
	favorite?: boolean;
	page: number;
	pageSize: number;
}

export const listRecipes = ({ search, tag, favorite, page, pageSize }: RecipeListParams) =>
	apiClient.get<RecipeListResponse>('/recipes', { search, tag, favorite, page, page_size: pageSize });

export const listTags = () => apiClient.get<string[]>('/recipes/tags');

export const getRecipe = (id: number, servings?: number) => apiClient.get<RecipeDetail>(`/recipes/${id}`, { servings });

export const updateRecipe = (id: number, update: RecipeUpdate) =>
	apiClient.patch<RecipeDetail>(`/recipes/${id}`, update);

export const setFavorite = (id: number, favorite: boolean) =>
	apiClient.post<RecipeDetail>(`/recipes/${id}/favorite`, { favorite });

export const deleteRecipe = (id: number) => apiClient.delete(`/recipes/${id}`);

export const importRecipe = (url: string) => apiClient.post<RecipeDetail>('/recipes/import', { url });

export const listImports = () => apiClient.get<ImportJob[]>('/imports');

export const buildShoppingList = (recipeIds: number[]) =>
	apiClient.post<{ items: ShoppingItem[] }>('/shopping-list', { recipeIds });
