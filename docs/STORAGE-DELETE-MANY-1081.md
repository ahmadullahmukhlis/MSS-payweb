# Add validated bounded local storage batch deletion

Storage.delete_many preflights a bounded selection using existing root validation, rejects duplicate resolved paths and directories, and counts deleted files. OS failures may cause partial deletion.
