import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { SAMPLE_SITE_URL } from '@/config/api';
import { importRecipe, listImports } from '@/services/api/recipes';

const SAMPLE_PAGES = [
	['Pancakes', 'recipes/pancakes.html'],
	['Beef chili', 'recipes/chili.html'],
	['Lemon herb salad', 'recipes/lemon-herb-salad.html'],
	['Cookies', 'recipes/cookies.html'],
	['Garlic bread', 'recipes/garlic-bread.html']
];

export const ImportRecipe = () => {
	const navigate = useNavigate();
	const queryClient = useQueryClient();
	const [url, setUrl] = useState('');

	const imports = useQuery({ queryKey: ['imports'], queryFn: listImports, staleTime: 0 });

	const run = useMutation({
		mutationFn: (target: string) => importRecipe(target),
		onSuccess: async recipe => {
			await queryClient.invalidateQueries({ queryKey: ['recipes'] });
			await queryClient.invalidateQueries({ queryKey: ['tags'] });
			navigate(`/recipes/${recipe.id}`);
		},
		onSettled: () => queryClient.invalidateQueries({ queryKey: ['imports'] })
	});

	const submit = (event: FormEvent) => {
		event.preventDefault();
		run.mutate(url);
	};

	return (
		<section>
			<h1>Import a recipe</h1>
			<p>Paste the address of a recipe page. The ingredients, steps and pictures are pulled out for you.</p>

			<form className="import" onSubmit={submit}>
				<input
					className="import__url"
					placeholder="https://example.com/a-recipe"
					value={url}
					onChange={event => setUrl(event.target.value)}
				/>
				<button type="submit" className="button button--primary">
					{run.isPending ? 'Importing…' : 'Import'}
				</button>
			</form>
			{run.isError && <p className="notice notice--error">Import failed: {run.error.message}</p>}

			<p className="import__samples">
				Try a page from the bundled <a href={`${SAMPLE_SITE_URL}/`}>sample site</a>:{' '}
				{SAMPLE_PAGES.map(([label, path]) => (
					<button key={path} type="button" className="tag" onClick={() => setUrl(`${SAMPLE_SITE_URL}/${path}`)}>
						{label}
					</button>
				))}
			</p>

			<h2>Recent imports</h2>
			<table className="table">
				<thead>
					<tr>
						<th>Page</th>
						<th>Status</th>
						<th>Extractor</th>
						<th>Result</th>
					</tr>
				</thead>
				<tbody>
					{(imports.data ?? []).map(job => (
						<tr key={job.id}>
							<td className="table__url">{job.url}</td>
							<td>
								<span className={`status status--${job.status}`}>{job.status}</span>
							</td>
							<td>{job.extractor}</td>
							<td>{job.recipeId ? <Link to={`/recipes/${job.recipeId}`}>Open recipe</Link> : job.error}</td>
						</tr>
					))}
				</tbody>
			</table>
			{imports.isSuccess && imports.data.length === 0 && <p className="notice">Nothing imported yet.</p>}
		</section>
	);
};
