import { useEffect, useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { getRecipe, updateRecipe } from '@/services/api/recipes';
import type { RecipeUpdate } from '@/types';

interface FormState {
	title: string;
	description: string;
	servings: string;
	prepMinutes: string;
	cookMinutes: string;
	tags: string;
	notes: string;
}

const EMPTY_FORM: FormState = {
	title: '',
	description: '',
	servings: '',
	prepMinutes: '',
	cookMinutes: '',
	tags: '',
	notes: ''
};

export const RecipeEdit = () => {
	const id = Number(useParams().id);
	const navigate = useNavigate();
	const queryClient = useQueryClient();
	const [form, setForm] = useState<FormState>(EMPTY_FORM);

	const recipe = useQuery({ queryKey: ['recipe', id, undefined], queryFn: () => getRecipe(id) });

	useEffect(() => {
		if (recipe.data) {
			setForm({
				title: recipe.data.title,
				description: recipe.data.description ?? '',
				servings: recipe.data.servings?.toString() ?? '',
				prepMinutes: recipe.data.prepMinutes?.toString() ?? '',
				cookMinutes: recipe.data.cookMinutes?.toString() ?? '',
				tags: recipe.data.tags.join(', '),
				notes: recipe.data.notes ?? ''
			});
		}
	}, [recipe.data]);

	const save = useMutation({
		mutationFn: (update: RecipeUpdate) => updateRecipe(id, update),
		onSuccess: async () => {
			await queryClient.invalidateQueries({ queryKey: ['recipe', id] });
			await queryClient.invalidateQueries({ queryKey: ['recipes'] });
			navigate(`/recipes/${id}`);
		}
	});

	const setField = (field: keyof FormState) => (event: { target: { value: string } }) =>
		setForm(current => ({ ...current, [field]: event.target.value }));

	const submit = (event: FormEvent) => {
		event.preventDefault();
		save.mutate({
			title: form.title,
			description: form.description || null,
			servings: Number(form.servings),
			prepMinutes: Number(form.prepMinutes),
			cookMinutes: Number(form.cookMinutes),
			tags: form.tags.split(','),
			notes: form.notes || null,
			favorite: recipe.data?.favorite ?? false
		});
	};

	if (recipe.isLoading) {
		return <p className="notice">Loading recipe…</p>;
	}

	if (recipe.isError) {
		return <p className="notice notice--error">Recipe not found.</p>;
	}

	return (
		<form className="form" onSubmit={submit}>
			<h1>Edit recipe</h1>
			<label>
				Title
				<input value={form.title} onChange={setField('title')} />
			</label>
			<label>
				Description
				<textarea rows={2} value={form.description} onChange={setField('description')} />
			</label>
			<div className="form__row">
				<label>
					Servings
					<input type="number" value={form.servings} onChange={setField('servings')} />
				</label>
				<label>
					Prep (minutes)
					<input type="number" value={form.prepMinutes} onChange={setField('prepMinutes')} />
				</label>
				<label>
					Cook (minutes)
					<input type="number" value={form.cookMinutes} onChange={setField('cookMinutes')} />
				</label>
			</div>
			<label>
				Tags (comma separated)
				<input value={form.tags} onChange={setField('tags')} />
			</label>
			<label>
				Notes
				<textarea rows={4} value={form.notes} onChange={setField('notes')} />
			</label>
			{save.isError && <p className="notice notice--error">Could not save: {save.error.message}</p>}
			<div className="form__actions">
				<button type="submit" className="button button--primary">
					Save
				</button>
				<Link className="button" to={`/recipes/${id}`}>
					Cancel
				</Link>
			</div>
		</form>
	);
};
