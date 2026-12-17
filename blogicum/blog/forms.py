from django import forms

from .models import Comment, Post, User


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ('title', 'text', 'pub_date', 'category', 'location', 'image')
        widgets = {
            'pub_date': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M:%S',
                attrs={'type': 'datetime-local', 'step': 1},
            ),
        }


class PostEditForm(PostForm):
    class Meta(PostForm.Meta):
        fields = PostForm.Meta.fields + ('is_published',)

    is_published = forms.TypedChoiceField(
        label='Опубликовано',
        choices=(('True', 'Да'), ('False', 'Нет')),
        coerce=lambda value: value == 'True',
        required=False,
        help_text='Выберите «Нет», чтобы снять пост с публикации.',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and self.instance.category_id is None:
            self.fields['category'].required = False

    def clean_is_published(self):
        value = self.cleaned_data['is_published']
        return self.instance.is_published if value == '' else value


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ('text',)


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')
