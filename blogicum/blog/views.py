from django import forms
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now
from django.views.decorators.http import require_POST

from core.constants import POSTS_BY_PAGE

from .forms import CommentForm, PostEditForm, PostForm, ProfileForm
from .models import Category, Post, User


def published_posts():
    return Q(
        is_published=True,
        pub_date__lte=now(),
        category__is_published=True,
    )


def post_queryset():
    return Post.objects.select_related('author', 'category', 'location')


def visible_post(user, post_id):
    visibility = published_posts()
    if user.is_authenticated:
        visibility |= Q(author=user)
    return get_object_or_404(post_queryset().filter(visibility), pk=post_id)


def post_page(request, posts):
    posts = posts.annotate(comment_count=Count('comments')).order_by(
        '-pub_date', '-pk',
    )
    return Paginator(posts, POSTS_BY_PAGE).get_page(request.GET.get('page'))


def index(request):
    posts = post_queryset().filter(published_posts())
    return render(request, 'blog/index.html', {
        'page_obj': post_page(request, posts),
    })


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True,
    )
    posts = post_queryset().filter(published_posts(), category=category)
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': post_page(request, posts),
    })


def profile(request, username):
    owner = get_object_or_404(User, username=username)
    posts = post_queryset().filter(author=owner)
    if request.user != owner:
        posts = posts.filter(published_posts())
    return render(request, 'blog/profile.html', {
        'profile': owner,
        'page_obj': post_page(request, posts),
    })


@login_required
def edit_profile(request):
    form = ProfileForm(
        request.POST if request.method == 'POST' else None,
        instance=request.user,
    )
    if form.is_valid():
        form.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/user.html', {'form': form})


def render_post(request, post, form):
    return render(request, 'blog/detail.html', {
        'post': post,
        'form': form,
        'comments': post.comments.select_related('author'),
    })


def post_detail(request, post_id):
    post = visible_post(request.user, post_id)
    return render_post(request, post, CommentForm())


def post_form(request, form_class, post=None):
    if request.method == 'POST':
        return form_class(request.POST, request.FILES, instance=post)
    return form_class(instance=post)


@login_required
def create_post(request):
    form = post_form(request, PostForm)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def change_post(request, post_id, *, delete=False):
    post = get_object_or_404(post_queryset(), pk=post_id)
    if request.user.pk != post.author_id:
        return redirect('blog:post_detail', post_id=post_id)
    if delete and request.method == 'POST':
        post.delete()
        return redirect('blog:index')
    form = post_form(request, PostEditForm, post)
    if not delete and form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/create.html', {
        'form': form,
        'mode': 'delete' if delete else 'edit',
    })


@login_required
@require_POST
def add_comment(request, post_id):
    post = visible_post(request.user, post_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render_post(request, post, form)


@login_required
def change_comment(request, post_id, comment_id, *, delete=False):
    post = visible_post(request.user, post_id)
    comment = get_object_or_404(post.comments, pk=comment_id)
    if request.user.pk != comment.author_id:
        return redirect('blog:post_detail', post_id=post_id)
    if delete and request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    data = request.POST if request.method == 'POST' else None
    form = forms.Form() if delete else CommentForm(data, instance=comment)
    if form.is_bound and form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {
        'comment': comment,
        'form': form,
        'mode': 'delete' if delete else 'edit',
    })
