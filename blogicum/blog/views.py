"""Страницы блога и обработчики пользовательских форм."""

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .constants import POSTS_PER_PAGE
from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post

User = get_user_model()


def paginate_posts(request, posts):
    """Подсчитывает комментарии в запросе ленты и выбирает страницу."""
    posts = (
        posts.with_details()
        .annotate(comment_count=Count('comments'))
        .order_by(*Post._meta.ordering)
    )
    return Paginator(posts, POSTS_PER_PAGE).get_page(request.GET.get('page'))


def visible_post(request, post_id):
    """Открывает скрытую или отложенную запись только её автору."""
    is_public = Q(pk__in=Post.objects.published().values('pk'))
    if request.user.is_authenticated:
        is_public |= Q(author=request.user)
    return get_object_or_404(
        Post.objects.with_details(), is_public, pk=post_id,
    )


def index(request):
    """Показывает общую ленту опубликованных записей."""
    page = paginate_posts(request, Post.objects.published())
    return render(request, 'blog/index.html', {'page_obj': page})


def category_posts(request, category_slug):
    """Показывает доступные публикации выбранной категории."""
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True,
    )
    page = paginate_posts(request, category.posts.published())
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': page,
    })


def profile(request, username):
    """Открывает профиль и показывает публикации с учётом их видимости."""
    owner = get_object_or_404(User, username=username)
    posts = owner.posts.all()
    if owner != request.user:
        posts = posts.published()
    return render(request, 'blog/profile.html', {
        'profile': owner,
        'page_obj': paginate_posts(request, posts),
    })


@login_required
def edit_profile(request):
    """Обновляет данные вошедшего пользователя."""
    data = request.POST if request.method == 'POST' else None
    form = ProfileForm(data, instance=request.user)
    if form.is_valid():
        owner = form.save()
        return redirect('blog:profile', username=owner.username)
    return render(request, 'blog/user.html', {'form': form})


def render_post(request, post, form):
    """Выводит запись, форму ответа и обсуждение."""
    return render(request, 'blog/detail.html', {
        'post': post,
        'form': form,
        'comments': post.comments.select_related('author'),
    })


def post_detail(request, post_id):
    """Открывает запись и обсуждение по её первичному ключу."""
    return render_post(request, visible_post(request, post_id), CommentForm())


@login_required
def create_post(request):
    """Сохраняет новую запись от имени вошедшего пользователя."""
    data = request.POST if request.method == 'POST' else None
    files = request.FILES if data is not None else None
    form = PostForm(data, files, instance=Post(author=request.user))
    if form.is_valid():
        form.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def edit_post(request, post_id):
    """Обновляет запись, если запрос отправил её автор."""
    post = get_object_or_404(Post, pk=post_id)
    if post.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    data = request.POST if request.method == 'POST' else None
    files = request.FILES if data is not None else None
    form = PostForm(data, files, instance=post)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    """Показывает подтверждение и удаляет запись по POST от её автора."""
    post = get_object_or_404(Post.objects.with_details(), pk=post_id)
    if post.author_id != request.user.pk:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {
        'form': PostForm(instance=post),
    })


@login_required
@require_POST
def add_comment(request, post_id):
    """Добавляет комментарий к доступной пользователю записи."""
    post = visible_post(request, post_id)
    form = CommentForm(
        request.POST,
        instance=Comment(post=post, author=request.user),
    )
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render_post(request, post, form)


def comment_for_author(request, post_id, comment_id):
    """Проверяет доступ к записи и принадлежность комментария."""
    visible_post(request, post_id)
    return get_object_or_404(
        Comment,
        pk=comment_id,
        post_id=post_id,
        author=request.user,
    )


@login_required
def edit_comment(request, post_id, comment_id):
    """Обновляет комментарий автора."""
    comment = comment_for_author(request, post_id, comment_id)
    data = request.POST if request.method == 'POST' else None
    form = CommentForm(data, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {
        'form': form,
        'comment': comment,
    })


@login_required
def delete_comment(request, post_id, comment_id):
    """Показывает подтверждение и удаляет комментарий по POST."""
    comment = comment_for_author(request, post_id, comment_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
