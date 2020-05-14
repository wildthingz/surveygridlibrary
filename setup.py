from setuptools import setup, find_packages
 
setup(name='surveygridlibrary',
      version='0.1',
      url='https://gitlab.com/hateaf/surveygridlibrary',
      license='GPL',
      author='Hatef Khadivi',
      author_email='hatef.khadivinassab@gmail.com',
      description='An open-source library for management of Survey systems used within Canada.',
      packages=find_packages(exclude=['tests']),
      long_description=open('README.md').read(),
      zip_safe=False)