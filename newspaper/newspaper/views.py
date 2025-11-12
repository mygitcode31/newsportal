from django.shortcuts import render

from django.urls import reverse_lazy 
from django.views.generic import TemplateView, ListView, DetailView, CreateView, View  
from django.utils import timezone
from datetime import timedelta


from newspaper.forms import ContactForm, NewsletterForm  
from newspaper.models import Post, Advertisement, Contact, OurTeam  

from django.contrib import messages 

from django.contrib.messages.views import SuccessMessageMixin 
from django.http import JsonResponse 


# duplicate code

class SidebarMixin:
     
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context["popular_posts"] = Post.objects.filter(
            published_at__isnull = False, status="active"
        ).order_by("-published_at")[:5]

        context["advertisement"] = (
            Advertisement.objects.all().order_by("-created_at").first()
        )

        return context 




# Create your views here.

class HomeView(SidebarMixin, TemplateView):
    template_name = "newsportal/home.html"
  


    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context["breaking_news"] = Post.objects.filter(
            published_at__isnull=False, status="active", is_breaking_news=True
        ).order_by("-published_at")[:3]

        context["featured_post"] = (
            Post.objects.filter(published_at__isnull=False, status="active")
            .order_by("-published_at", "-views_count")
            .first()
        )


        context["trending_news"] = Post.objects.filter(
            published_at__isnull=False, status="active"
        ).order_by("-published_at")[:4]

        one_week_ago = timezone.now() -timedelta(days=7)
        context["weekly_top_posts"] = Post.objects.filter(
            published_at__isnull=False, status="active", published_at__gte=one_week_ago
        ).order_by("-published_at", "-views_count")[:5]

        return context 
    


class PostListView(SidebarMixin, ListView):
    model = Post
    template_name = "newsportal/list/list.html"
    context_object_name = "posts"
    paginate_by = 1


    def get_queryset(self):
        return Post.objects.filter(
            published_at__isnull=False, status="active"
        ).order_by("-published_at")

        return context 
    

class PostDetailView(SidebarMixin, DetailView):
    model = Post
    template_name = "newsportal/detail/detail.html"
    context_object_name = "post"

    def get_queryset(self):
        query = super().get_queryset()
        query = query.filter(published_at__isnull=False, status="active")
        return query 
    

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # increasing the views count of currently viewed post.
        current_post = self.object 
        current_post.views_count += 1
        current_post.save()

        context["related_articles"] = (
            Post.objects.filter(
                published_at__isnull=False,
                status="active",
                category=self.object.category,
            )
            .exclude(id=self.object.id)
            .order_by("-published_at", "-views_count")[:2]
        )
        return context 
    

class ContactCreateView(SuccessMessageMixin, CreateView):
    model = Contact
    template_name = "newsportal/contact.html"
    form_class = ContactForm
    success_url = reverse_lazy("contact")

    def form_invalid(self, form):
        messages.error(
            self.request,
            "There was an error sending your message. Please check the form.",
        )
        return super().form_invalid(form)
    

class PostByCategoryView(SidebarMixin, ListView):
    model = Post
    template_name = "newsportal/list/list.html"
    context_object_name = "posts"
    paginate_by = 1

    def get_queryset(self):
        query = super().get_queryset()
        query = query.filter(
            published_at__isnull=False,
            status="active",
            category__id=self.kwargs["category_id"],
        ).order_by("-published_at")
        return query 
    

class PostByTagView(SidebarMixin, ListView):
    model = Post
    template_name = "newsportal/list/list.html"
    context_object_name = "posts"
    paginate_by = 1

    def get_queryset(self):
        query = super().get_queryset()
        query = query.filter(
            published_at__isnull=False,
            status="active",
            tag__id=self.kwargs["tag_id"],
        ).order_by("-published_at")
        return query 
    



class NewsletterView(View):
    def post(self, request):
        is_ajax = request.headers.get("x-requested-with")
        if is_ajax == "XMLHttpRequest":
            form = NewsletterForm(request.POST)
            if form.is_valid():
                form.save()
                return JsonResponse(
                    {
                        "Success": True,
                        "message": "Successfully subscribed to the newsletter.",
                    },
                    status=201,
                )
            else:
                return JsonResponse(
                    {
                        "success": False,
                        "message": "Cannot subscribe to the newsletter.",
                    },
                    status=400,
                )
        else:
            return JsonResponse(
                {
                    "success": False,
                    "message": "Cannot process. Must be an AJAX XMLHttpRequest",
                },
                status=400,
            )
        


class AboutView(TemplateView):
    template_name = "newsportal/about.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["our_teams"] = OurTeam.objects.all()
        return context 


#for search bar
from django.core.paginator import PageNotAnInteger, Paginator 
from django.db.models import Q

# | => OR
# & => AND 

class PostSearchView(View):
    template_name = "newsportal/list/list.html"

    def get(self, request):
        # query=nepal search => title=nepal or content=nepal
        print(request.GET)
        query = request.GET["query"]  # nepal == Nepal {case sensitive data} (like key:value pair where query is like key and nepal is like value)
        post_list = Post.objects.filter(
            (Q(title__icontains=query) | Q(content__icontains=query)) #{case sensitive data} => icontains
            & Q(status="active")
            & Q(published_at__isnull=False)
        ).order_by(
            "-published_at"   # latest vala 
        ) # QuerySet => ORM

        # pagination start 
        page = request.GET.get("page", 1) # 1
        paginate_by = 1
        paginator = Paginator(post_list, paginate_by)
        try:
            posts = paginator.page(page)
        except PageNotAnInteger:
            posts=paginator.page(1)
        # pagiantion end

        popular_posts = Post.objects.filter(
            published_at__isnull=False, status="active"
        ).order_by("-published_at")[:5]
        advertisement = Advertisement.objects.all().order_by("-created_at").first()

        return render(
            request, 
            self.template_name,
            {
                "page_obj": posts,
                "query": query,
                "popular_post":popular_posts,
                "advertisement": advertisement,
            },
        )
