"""Публикации, категории и местоположения."""

from django.conf import settings
from django.db import models
from django.utils import timezone

from .constants import DISPLAY_LENGTH, MAX_TITLE_LENGTH


class PublishedModel(models.Model):
    """Общие поля для сущностей, видимостью которых управляет администратор."""

    is_published = models.BooleanField(
        'Опубликовано',
        default=True,
        help_text='Снимите галочку, чтобы скрыть публикацию.',
    )
    created_at = models.DateTimeField('Добавлено', auto_now_add=True)

    class Meta:
        abstract = True


class Category(PublishedModel):
    """Рубрика публикаций с уникальным адресом."""

    title = models.CharField('Заголовок', max_length=MAX_TITLE_LENGTH)
    description = models.TextField('Описание')
    slug = models.SlugField(
        'Идентификатор',
        unique=True,
        help_text='Идентификатор страницы для URL; '
                  'разрешены символы латиницы, цифры, дефис и подчёркивание.',
    )

    class Meta:
        verbose_name = 'категория'
        verbose_name_plural = 'Категории'

    def __str__(self):
        return self.title[:DISPLAY_LENGTH]


class Location(PublishedModel):
    """Место, которое автор может указать в публикации."""

    name = models.CharField('Название места', max_length=MAX_TITLE_LENGTH)

    class Meta:
        verbose_name = 'местоположение'
        verbose_name_plural = 'Местоположения'

    def __str__(self):
        return self.name[:DISPLAY_LENGTH]


class PostQuerySet(models.QuerySet):
    """Запросы к публикациям с общими правилами видимости."""

    def published(self):
        return self.filter(
            is_published=True,
            pub_date__lte=timezone.now(),
            category__is_published=True,
        )

    def with_details(self):
        return self.select_related('author', 'category', 'location')


class Post(PublishedModel):
    """Запись автора с датой публикации."""

    title = models.CharField('Заголовок', max_length=MAX_TITLE_LENGTH)
    text = models.TextField('Текст')
    pub_date = models.DateTimeField(
        'Дата и время публикации',
        help_text='Если установить дату и время в будущем — '
                  'можно делать отложенные публикации.',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='Автор публикации',
    )
    location = models.ForeignKey(
        Location,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        verbose_name='Местоположение',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Категория',
    )
    image = models.ImageField('Изображение', upload_to='posts/', blank=True)

    objects = PostQuerySet.as_manager()

    class Meta:
        default_related_name = 'posts'
        ordering = ('-pub_date', '-pk')
        verbose_name = 'публикация'
        verbose_name_plural = 'Публикации'

    def __str__(self):
        return self.title[:DISPLAY_LENGTH]


class Comment(models.Model):
    """Ответ пользователя в обсуждении публикации."""

    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='Публикация',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='Автор',
    )
    text = models.TextField('Текст комментария')
    created_at = models.DateTimeField('Добавлено', auto_now_add=True)

    class Meta:
        ordering = ('created_at', 'pk')
        verbose_name = 'комментарий'
        verbose_name_plural = 'Комментарии'

    def __str__(self):
        return self.text[:DISPLAY_LENGTH]
