import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { deleteRecipe, getRecipe, setFavorite } from '@/services/api/recipes';
import { formatDuration, formatIngredient } from '@/utils/format';

export const RecipeDetail = () => {
	const id = Number(useParams().id);
	const navigate = useNavigate();
	const queryClient = useQueryClient();
	// Undefined until the cook changes it: the recipe's own serving count applies.
	const [servings, setServings] = useState<number | undefined>();

	const recipe = useQuery({
		queryKey: ['recipe', id, servings],
		queryFn: () => getRecipe(id, servings),
		placeholderData: keepPreviousData
	});

	const favorite = useMutation({
		mutationFn: (next: boolean) => setFavorite(id, next),
		onSuccess: () => queryClient.invalidateQueries({ queryKey: ['recipe', id] })
	});

	const remove = useMutation({
		mutationFn: () => deleteRecipe(id),
		onSuccess: () => navigate('/')
	});

	if (recipe.isLoading) {
		return <p className="notice">Loading recipe…</p>;
	}

	if (recipe.isError || !recipe.data) {
		return <p className="notice notice--error">Recipe not found.</p>;
	}

	const data = recipe.data;
	const shownServings = servings ?? data.servings;

	return (
		<article className="detail">
			<div className="detail__header">
				<h1>{data.title}</h1>
				<div className="detail__actions">
					<button type="button" className="button" onClick={() => favorite.mutate(!data.favorite)}>
						{data.favorite ? '★' : '☆'}
					</button>
					<Link className="button" to={`/recipes/${id}/edit`}>
						Edit
					</Link>
					<button type="button" className="button button--danger" onClick={() => remove.mutate()}>
						Delete
					</button>
				</div>
			</div>

			{data.description && <p className="detail__description">{data.description}</p>}

			<p className="detail__meta">
				Prep {formatDuration(data.prepMinutes)} · Cook {formatDuration(data.cookMinutes)} · Total{' '}
				{formatDuration(data.totalMinutes)}
				{data.sourceUrl && (
					<>
						{' · '}
						<a href={data.sourceUrl} target="_blank" rel="noreferrer">
							Source
						</a>
					</>
				)}
			</p>

			<div className="tags">
				{data.tags.map(tag => (
					<span key={tag} className="tag">
						{tag}
					</span>
				))}
			</div>

			{data.images.length > 0 && (
				<div className="detail__images">
					{data.images.map(image => (
						<img key={image.id} src={image.url} />
					))}
				</div>
			)}

			<div className="detail__columns">
				<section>
					<h2>Ingredients</h2>
					{shownServings !== null && shownServings !== undefined && (
						<div className="stepper">
							<button type="button" className="button" onClick={() => setServings(shownServings - 1)}>
								−
							</button>
							<span>Serves {shownServings}</span>
							<button type="button" className="button" onClick={() => setServings(shownServings + 1)}>
								+
							</button>
						</div>
					)}
					<ul className="ingredients">
						{data.ingredients.map(ingredient => (
							<li key={ingredient.id}>{formatIngredient(ingredient)}</li>
						))}
					</ul>
				</section>

				<section>
					<h2>Steps</h2>
					<ol className="steps">
						{data.steps.map(step => (
							<li key={step.id}>{step.text}</li>
						))}
					</ol>
					{data.notes && (
						<>
							<h2>Notes</h2>
							<p>{data.notes}</p>
						</>
					)}
				</section>
			</div>
		</article>
	);
};
