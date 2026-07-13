from django.contrib.auth import login, logout
from django.contrib.auth.views import LoginView
from django.views.generic import FormView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.shortcuts import redirect, render
from .forms import RegistrationForm, ProfileForm
from .models import UserProfile
from django.contrib.gis.geos import fromstr

class RegisterView(FormView):
    template_name = 'accounts/register.html'
    form_class = RegistrationForm
    success_url = reverse_lazy('home')

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        return super().form_valid(form)

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('home')
        return super().dispatch(request, *args, **kwargs)

class CustomLoginView(LoginView):
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True

def logout_view(request):
    logout(request)
    return redirect('login')

class ProfileView(LoginRequiredMixin, UpdateView):
    model = UserProfile
    form_class = ProfileForm
    template_name = 'accounts/profile.html'
    success_url = reverse_lazy('profile')

    def get_object(self, queryset=None):
        return self.request.user.profile

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        profile = form.save(commit=False)
        lat = form.cleaned_data.get('latitude')
        lng = form.cleaned_data.get('longitude')
        if lat is not None and lng is not None:
            profile.home_location = fromstr(f'POINT({lng} {lat})', srid=4326)
        profile.save()
        return super().form_valid(form)
