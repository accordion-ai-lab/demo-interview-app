import { Link } from 'react-router-dom';
import type { RecipeSummary } from '@/types';
import { formatDuration } from '@/utils/format';

interface RecipeCardProps {
	recipe: RecipeSummary;
	selected: boolean;
	onToggleSelected: () => void;
	onTagClick: (tag: string) => void;
}

export const RecipeCard = ({ recipe, selected, onToggleSelected, onTagClick }: RecipeCardProps) => (
	<article className={`card${selected ? ' card--selected' : ''}`}>
		<Link to={`/recipes/${recipe.id}`} className="card__image">
			{recipe.imageUrl ? <img src={recipe.imageUrl} /> : <div className="card__placeholder" />}
		</Link>
		<div className="card__body">
			<h2 className="card__title">
				<Link to={`/recipes/${recipe.id}`}>{recipe.title}</Link>
				{recipe.favorite && <span className="card__favorite">★</span>}
			</h2>
			{recipe.description && <p className="card__description">{recipe.description}</p>}
			<p className="card__meta">
				{formatDuration(recipe.totalMinutes)}
				{recipe.servings ? ` · serves ${recipe.servings}` : ''}
			</p>
			<div className="tags">
				{recipe.tags.map(tag => (
					<button key={tag} type="button" className="tag" onClick={() => onTagClick(tag)}>
						{tag}
					</button>
				))}
			</div>
			<label className="card__select">
				<input type="checkbox" checked={selected} onChange={onToggleSelected} />
				Add to shopping list
			</label>
		</div>
	</article>
);
