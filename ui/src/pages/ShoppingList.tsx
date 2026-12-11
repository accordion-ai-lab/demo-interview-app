import { Link, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { buildShoppingList } from '@/services/api/recipes';
import { formatQuantity } from '@/utils/format';

export const ShoppingList = () => {
	const [params] = useSearchParams();
	const ids = (params.get('ids') ?? '')
		.split(',')
		.map(Number)
		.filter(id => id > 0);

	const list = useQuery({
		queryKey: ['shopping-list', ids],
		queryFn: () => buildShoppingList(ids),
		enabled: ids.length > 0
	});

	if (ids.length === 0) {
		return (
			<p className="notice">
				No recipes selected. <Link to="/">Pick some recipes</Link> first.
			</p>
		);
	}

	return (
		<section>
			<h1>Shopping list</h1>
			{list.isLoading && <p className="notice">Building your list…</p>}
			{list.isError && <p className="notice notice--error">Could not build the shopping list.</p>}
			<ul className="shopping">
				{(list.data?.items ?? []).map(item => (
					<li key={item.name}>
						<label>
							<input type="checkbox" />
							<span className="shopping__amount">
								{[formatQuantity(item.quantity), item.unit].filter(Boolean).join(' ')}
							</span>
							<span className="shopping__name">{item.name}</span>
							<span className="shopping__recipes">{item.recipes.join(', ')}</span>
						</label>
					</li>
				))}
			</ul>
			<Link className="button" to="/">
				Back to recipes
			</Link>
		</section>
	);
};
