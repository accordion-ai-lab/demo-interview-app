import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { RecipeCard } from '@/components/RecipeCard';
import { listRecipes, listTags } from '@/services/api/recipes';

const PAGE_SIZE = 6;

export const RecipeList = () => {
	const navigate = useNavigate();
	const [search, setSearch] = useState('');
	const [tag, setTag] = useState<string | undefined>();
	const [favoritesOnly, setFavoritesOnly] = useState(false);
	const [page, setPage] = useState(1);
	// Positions (within the visible page) of the recipes ticked for the shopping list.
	const [selected, setSelected] = useState<number[]>([]);

	const recipes = useQuery({
		queryKey: ['recipes', { search, tag, favoritesOnly, page }],
		queryFn: () => listRecipes({ search, tag, favorite: favoritesOnly, page, pageSize: PAGE_SIZE })
	});
	const tags = useQuery({ queryKey: ['tags'], queryFn: listTags });

	const items = recipes.data?.items ?? [];
	const totalPages = Math.max(1, Math.ceil((recipes.data?.total ?? 0) / PAGE_SIZE));

	const toggleSelected = (index: number) => {
		setSelected(current => (current.includes(index) ? current.filter(i => i !== index) : [...current, index]));
	};

	const selectTag = (next: string | undefined) => {
		setTag(next);
		setPage(1);
	};

	const openShoppingList = () => {
		const ids = items.filter((_, index) => selected.includes(index)).map(recipe => recipe.id);

		navigate(`/shopping-list?ids=${ids.join(',')}`);
	};

	return (
		<section>
			<div className="toolbar">
				<input
					type="search"
					className="toolbar__search"
					placeholder="Search recipes…"
					value={search}
					onChange={event => setSearch(event.target.value)}
				/>
				<label className="toolbar__toggle">
					<input
						type="checkbox"
						checked={favoritesOnly}
						onChange={event => {
							setFavoritesOnly(event.target.checked);
							setPage(1);
						}}
					/>
					Favorites only
				</label>
				<button
					type="button"
					className="button button--primary"
					disabled={selected.length === 0}
					onClick={openShoppingList}>
					Shopping list ({selected.length})
				</button>
			</div>

			<div className="tags tags--filter">
				<button type="button" className={`tag${tag ? '' : ' tag--active'}`} onClick={() => selectTag(undefined)}>
					all
				</button>
				{(tags.data ?? []).map(name => (
					<button
						key={name}
						type="button"
						className={`tag${tag === name ? ' tag--active' : ''}`}
						onClick={() => selectTag(name)}>
						{name}
					</button>
				))}
			</div>

			{recipes.isLoading && <p className="notice">Loading recipes…</p>}
			{recipes.isError && <p className="notice notice--error">Could not load recipes.</p>}
			{recipes.isSuccess && items.length === 0 && <p className="notice">No recipes match.</p>}

			<div className="grid">
				{items.map((recipe, index) => (
					<RecipeCard
						key={recipe.id}
						recipe={recipe}
						selected={selected.includes(index)}
						onToggleSelected={() => toggleSelected(index)}
						onTagClick={selectTag}
					/>
				))}
			</div>

			<div className="pager">
				<button type="button" className="button" disabled={page <= 1} onClick={() => setPage(page - 1)}>
					Previous
				</button>
				<span>
					Page {page} of {totalPages}
				</span>
				<button type="button" className="button" disabled={page >= totalPages} onClick={() => setPage(page + 1)}>
					Next
				</button>
			</div>
		</section>
	);
};
