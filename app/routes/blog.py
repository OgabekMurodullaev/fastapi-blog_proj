from typing import List

from fastapi import APIRouter, Depends, HTTPException,status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from database.connection import get_db
from models.blog import BlogPost, User
from schemas.blog import Blog, BlogCreate, BlogWithAuthor, BlogUpdate
from utils.auth import get_current_user

router = APIRouter(prefix="/blogs", tags=["Blog"])

@router.post("/", response_model=Blog)
async def create_blog(
        blog: BlogCreate,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    db_blog = BlogPost(
        title = blog.title,
        content = blog.content,
        author_id = current_user.id
    )

    db.add(db_blog)
    await db.commit()
    await db.refresh(db_blog)
    return db_blog

@router.get("/", response_model=List[BlogWithAuthor])
async def get_all_blogs(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(BlogPost).options(selectinload(BlogPost.author))
        .offset(skip)
        .limit(limit)
    )
    blogs = result.scalars().all()

    blog_list = []
    for blog in blogs:
        blog_dict = {
            "id": blog.id,
            "title": blog.title,
            "content": blog.content,
            "author_id": blog.author_id,
            "created_at": blog.created_at,
            "updated_at": blog.updated_at,
            "author": blog.author.full_name
        }
        blog_list.append(blog_dict)
    return blog_list

@router.get("/{blog_id}", response_model=BlogWithAuthor)
async def get_blog(blog_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(BlogPost)
        .options(selectinload(BlogPost.author))
        .where(BlogPost.id == blog_id)
    )
    blog = result.scalar_one_or_none()

    if not blog:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Blog not found"
        )

    blog_dict = {
        "id": blog.id,
        "title": blog.title,
        "content": blog.content,
        "author_id": blog.author_id,
        "created_at": blog.created_at,
        "updated_at": blog.updated_at,
        "author": blog.author.full_name
    }
    return BlogWithAuthor(**blog_dict)

@router.put("/{blog_id}", response_model=Blog)
async def update_blog(
        blog_id: int,
        blog_update: BlogUpdate,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(BlogPost).where(BlogPost.id == blog_id))
    blog = result.scalar_one_or_none()

    if not blog:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Blog not found"
        )

    if blog.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )

    update_data = blog_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(blog, field, value)

    await db.commit()
    await db.refresh(blog)
    return blog

@router.delete("/{blog_id}")
async def delete_blog(
        blog_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(BlogPost).where(BlogPost.id == blog_id))
    blog = result.scalar_one_or_none()

    if not blog:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Blog not found"
        )

    if blog.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )

    await db.delete(blog)
    await db.commit()
    return {"message": "Blog deleted successfully"}

@router.get("/my/posts", response_model=List[Blog])
async def get_my_blogs(
        skip: int = 0,
        limit: int = 100,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(BlogPost)
        .where(BlogPost.author_id == current_user.id)
        .offset(skip)
        .limit(limit)
    )
    blogs = result.scalars().all()
    return blogs