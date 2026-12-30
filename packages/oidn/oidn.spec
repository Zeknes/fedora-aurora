Name:           oidn
Version:        2.5.1
Release:        6%{?dist}.aurora1
Summary:        Open Image Denoise CPU runtime for ray-traced images
License:        Apache-2.0
URL:            https://www.openimagedenoise.org/
Source0:        https://github.com/OpenImageDenoise/oidn/releases/download/v%{version}/oidn-%{version}.src.tar.gz

BuildRequires:  cmake
BuildRequires:  gcc-c++
BuildRequires:  ispc >= 1.30.0
BuildRequires:  pkgconfig(tbb)
BuildRequires:  python3
Provides:       oidn-libs%{?_isa} = %{version}-%{release}

%description
The Open Image Denoise library filters noise from ray-traced images.
This build provides the CPU filter and its weights for applications
such as Blender.

%package devel
Summary:        Development files for Open Image Denoise
Requires:       %{name}%{?_isa} = %{version}-%{release}

%description devel
Headers and CMake files for applications using Open Image Denoise.

%prep
%autosetup

%build
%cmake -DOIDN_DEVICE_CPU=ON -DOIDN_APPS=OFF \
    -DOIDN_INSTALL_DEPENDENCIES=OFF -DCMAKE_SKIP_INSTALL_RPATH=ON
%cmake_build

%install
%cmake_install
# Install the upstream notices with the runtime.
rm -r %{buildroot}%{_docdir}/OpenImageDenoise

%check
test -s %{buildroot}%{_libdir}/libOpenImageDenoise_device_cpu.so.%{version}

%files
%license LICENSE.txt third-party-programs*.txt
%doc README.md
%{_libdir}/libOpenImageDenoise*.so.*

%files devel
%{_includedir}/OpenImageDenoise/
%{_libdir}/cmake/OpenImageDenoise-%{version}/
%{_libdir}/libOpenImageDenoise.so

%changelog
* Wed Dec 30 2026 Ryan Murray <ryan@aurorasilicon.org> - 2.5.1-6.aurora1
- Build the CPU runtime and headers on arm64.
