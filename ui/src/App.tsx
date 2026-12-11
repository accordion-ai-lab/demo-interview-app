import { NavLink, Route, Routes } from 'react-router-dom';
import { RecipeList } from './pages/RecipeList';
import { RecipeDetail } from './pages/RecipeDetail';
import { RecipeEdit } from './pages/RecipeEdit';
import { ImportRecipe } from './pages/ImportRecipe';
import { ShoppingList } from './pages/ShoppingList';

export const App = () => (
	<div className="shell">
		<header className="shell__header">
			<NavLink to="/" className="shell__brand">
				Recipe Box
			</NavLink>
			<nav className="shell__nav">
				<NavLink to="/" end>
					Recipes
				</NavLink>
				<NavLink to="/import">Import</NavLink>
			</nav>
		</header>
		<main className="shell__main">
			<Routes>
				<Route path="/" element={<RecipeList />} />
				<Route path="/import" element={<ImportRecipe />} />
				<Route path="/shopping-list" element={<ShoppingList />} />
				<Route path="/recipes/:id" element={<RecipeDetail />} />
				<Route path="/recipes/:id/edit" element={<RecipeEdit />} />
				<Route path="*" element={<p className="notice">Page not found.</p>} />
			</Routes>
		</main>
	</div>
);
